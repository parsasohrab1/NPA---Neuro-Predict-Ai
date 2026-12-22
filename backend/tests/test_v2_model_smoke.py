"""Synthetic engineering smoke tests; not clinical validation."""
import torch
from app.services.ai_model_service import MultiModalNeuralNetwork

def test_forward_backward():
    torch.manual_seed(42)
    model = MultiModalNeuralNetwork(input_dim=50)
    model.train()
    x = torch.randn(8, 50)
    target = torch.tensor([[0.], [1.]] * 4)
    alz, park = model(x)
    for output in (alz, park):
        assert output.shape == (8, 1)
        assert torch.isfinite(output).all()
        assert ((output >= 0) & (output <= 1)).all()
    loss = torch.nn.functional.binary_cross_entropy(alz, target) + torch.nn.functional.binary_cross_entropy(park, target)
    loss.backward()
    assert torch.isfinite(loss)
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters() if p.requires_grad)
