from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.api.analysis_3d import generate_correlation_plot, generate_feature_space_plot, generate_surface_plot


def rows():
    return [(None, SimpleNamespace(mmse_score=i, moca_score=2*i, amyloid_beta=3*i,
                                   tau_protein=4*i, hippocampal_volume=5*i), None)
            for i in range(1, 6)]


def test_correlation_uses_observations():
    result = generate_correlation_plot(rows())
    assert result["stats"]["complete_records"] == 5
    assert all(abs(v-1) < 1e-8 for v in result["traces"][0]["z"])


def test_pca_is_reproducible_and_requires_data():
    assert generate_feature_space_plot(rows()) == generate_feature_space_plot(rows())
    assert generate_feature_space_plot([])["traces"] == []


def test_surface_requires_imaging():
    with pytest.raises(HTTPException) as exc:
        generate_surface_plot([])
    assert exc.value.status_code == 422
