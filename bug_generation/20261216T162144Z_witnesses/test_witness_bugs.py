import pytest
import torch

from ace_kernels.compound import CompoundLoss, CompoundConfig
from ace_kernels.config import ACEConfig
from ace_kernels.registry import ace_loss
from ace_kernels.kernels import HAS_TRITON


@pytest.fixture(autouse=True)
def ensure_cuda_and_triton():
    if not torch.cuda.is_available():
        pytest.fail("CUDA is required for these tests")
    if not HAS_TRITON:
        pytest.fail("Triton is required for these tests")
    yield


def test_b1():
    """Compound fused CE term must equal PyTorch reference."""
    from ace_kernels.compound import CompoundConfig, CompoundLoss

    torch.manual_seed(10)
    B, C, H, W = 2, 3, 4, 4
    device = torch.device("cuda")

    input_t = torch.randn(B, C, H, W, device=device, dtype=torch.float32, requires_grad=True)
    target = torch.randint(0, C, (B, 1, H, W), device=device)

    config = CompoundConfig()
    loss_fused = CompoundLoss(impl="fused", config=config)(input_t, target)
    loss_torch = CompoundLoss(impl="torch", config=config)(input_t, target)

    torch.testing.assert_close(loss_fused, loss_torch, rtol=1e-3, atol=1e-4)

    loss_fused.backward()
    grad_fused = input_t.grad.clone()
    input_t.grad = None

    input_t_for_torch = input_t.detach().clone().requires_grad_(True)
    loss_torch = CompoundLoss(impl="torch", config=config)(input_t_for_torch, target)
    loss_torch.backward()
    grad_torch = input_t_for_torch.grad

    torch.testing.assert_close(grad_fused, grad_torch, rtol=1e-3, atol=1e-4)


def test_b2():
    """Empty-class reduction jacobian must be zero for absent classes."""
    from ace_kernels.kernels.epilogue import epilogue_triton

    B, C, K = 2, 3, 4
    device = torch.device("cuda")

    hist = torch.zeros((3, B, C, K), device=device, dtype=torch.float32)
    hist[0] = 1.0  # weight: all bins non-empty (above empty_weight=0.01)
    hist[1] = torch.rand(B, C, K, device=device, dtype=torch.float32)

    # batch 0, class 0 is absent (sum_y = 0)
    hist[2, 0, 0, :] = 0.0
    # other classes present
    hist[2, 0, 1, :] = 1.0
    hist[2, 0, 2, :] = 1.0
    hist[2, 1, :, :] = 1.0

    config = ACEConfig(
        binning="soft",
        num_bins=K,
        ignore_empty_classes=True,
        reduction="mean",
        include_background=True,
    )
    loss, coef, d, jac = epilogue_triton(hist, config, 2)

    # For absent class, jac must be zero (present mask applied)
    assert torch.abs(jac[0, 0]) < 1e-6, f"Expected zero jac for absent class, got {jac[0, 0].item()}"


def test_b3():
    """Upsampled compound fused path must not read out-of-bounds at right edge."""
    from ace_kernels.compound import CompoundConfig, CompoundLoss

    torch.manual_seed(20)
    B, C, h, w = 1, 2, 3, 3
    H, W = 5, 5
    device = torch.device("cuda")

    input_t = torch.randn(B, C, h, w, device=device, dtype=torch.float32, requires_grad=True)
    target = torch.zeros((B, 1, H, W), device=device, dtype=torch.long)
    # Ensure both classes appear to avoid empty-class issues when ignore_empty_classes=False
    target[0, 0, :, :3] = 0
    target[0, 0, :, 3:] = 1

    config = CompoundConfig(ce_weight=0.0, ignore_empty_classes=False)
    loss_fused = CompoundLoss(impl="fused", config=config)(input_t, target)
    loss_torch = CompoundLoss(impl="torch", config=config)(input_t, target)

    torch.testing.assert_close(loss_fused, loss_torch, rtol=1e-3, atol=1e-4)

    loss_fused.backward()
    grad_fused = input_t.grad.clone()
    input_t.grad = None

    input_t_for_torch = input_t.detach().clone().requires_grad_(True)
    loss_torch = CompoundLoss(impl="torch", config=config)(input_t_for_torch, target)
    loss_torch.backward()
    grad_torch = input_t_for_torch.grad

    torch.testing.assert_close(grad_fused, grad_torch, rtol=1e-3, atol=1e-4)


def test_b4():
    """device_cache must not spawn helper thread during CUDA graph capture."""
    from ace_kernels.kernels.bins import edge_table

    device = torch.device("cuda")
    edge_table.cache_clear()  # ensure cold cache

    assert not torch.cuda.is_current_stream_capturing()

    stream = torch.cuda.Stream()
    with torch.cuda.stream(stream):
        graph = torch.cuda.CUDAGraph()
        try:
            with torch.cuda.graph(graph):
                edge_table(4, device)
        except Exception as e:
            pytest.fail(f"CUDA graph capture failed due to device_cache threading: {e}")

        graph.replay()
        torch.cuda.synchronize()

    # Normal call still works after capture
    table = edge_table(4, device)
    assert table is not None and table.shape[0] == 4


def test_b5():
    """device_cache with maxsize 1 evicts previous entries; maxsize 64 does not."""
    from ace_kernels.kernels.soft_hist import soft_tables

    device = torch.device("cuda")
    soft_tables.cache_clear()  # ensure clean state

    first = soft_tables(20, device)
    _ = soft_tables(40, device)
    third = soft_tables(20, device)

    # With maxsize=64, the first table remains cached and the same object is returned.
    # With maxsize=1, it would be evicted and rebuilt, yielding a new tensor object.
    assert first[0] is third[0], "Cache evicted previous entry (maxsize too small)"
