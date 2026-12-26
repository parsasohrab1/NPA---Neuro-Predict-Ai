# NeuroPredict AI software requirements, version 3

This specification covers the current research prediction API and clinician review page. It supersedes the [historical v2 proposal](SRS_v2_historical.md). The project has no authorization for clinical decision making. No model described here has demonstrated clinical validity.

## 1. Scope and roles

- The research dashboard on port 3000 runs offline. The optional [clinician workspace](../../frontend/README.md) on port 3080 reads synthetic records through the API. Its proxy allows login, identity checks and authorized reads.
- The evaluation target is Parkinson cohort membership versus controls. The demographic [benchmark](../ai-ml/REAL_COHORT_BENCHMARK.md) runs separately from the web service. The existing API retains Alzheimer and Parkinson score fields for compatibility.
- The imaging, data fusion and longitudinal services have separate interfaces. Uploading an image does not cause the prediction endpoint to extract image features.

## 2. Functional requirements

| ID | Requirement | Verification |
| --- | --- | --- |
| FR-01 | Authenticate each request. Doctors can review only patients currently assigned to them. Administrators can review all. Resolve indirect identifiers through the database. Deny missing or inaccessible records without disclosing their contents. | [Assignment tests](../../backend/tests/integration/test_patient_scope.py), [FHIR reads](../../backend/tests/integration/test_fhir_integration.py) |
| FR-02 | For POST /predictions, use the latest medical record by visit date and ID. Return 400 for no record and 422 listing invalid required inputs. | [Input checks](../../backend/app/services/prediction_inputs.py) |
| FR-03 | Use the checkpoint and matching preprocessing sidecar described below. Return 503 when unavailable. Allow synthetic scores only with explicit mock opt-in in development or test. | [Availability tests](../../backend/tests/unit/services/test_model_availability.py) |
| FR-04 | Return only complete scores for the requested disease in the prediction response. Include a clinical validation warning for new, stored and reviewed results. Suppress unsupported attributions and clinical recommendations, including historical values. | [Prediction schema](../../backend/app/schemas/prediction.py), [workflow tests](../../backend/tests/e2e/test_complete_workflows.py) |
| FR-05 | Store model name, version and scores with the prediction. Record creation in the audit log. A review records the reviewer and timestamp. Review status does not establish model validity. | [Prediction routes](../../backend/app/api/predictions.py) |
| FR-06 | Display the warning alongside each score card, preserve zero scores, indicate missing results, and clear the record view on logout or idle timeout. | [Browser checks](../../tests/clinical_browser.py) |

## 3. Inference contract

The [input builder](../../backend/app/services/prediction_inputs.py) requires a valid birth date, supported gender encoding, years of education, five cognitive measures, three biomarkers, APOE status and five structural measurements. The [vectorizer](../../backend/app/services/feature_preprocessing.py) creates 50 ordered float32 values. Seventeen are structured inputs, 32 are optional image feature slots and one is padding. The current HTTP path leaves the optional slots at zero. The cognitive test field `attention_score` is a measurement.

The checkpoint sidecar must match the feature order and checkpoint digest. Apply its training center and scale before inference. The [PyTorch network](../../backend/app/services/ai_model_service.py) uses shared fully connected layers of widths 256, 128 and 64 with ReLU, batch normalization and dropout. Each disease has a separate 32-unit hidden layer and a sigmoid output. There is no CNN or learned attention layer in this path.

The low, medium and high bands use cutoffs of 0.33 and 0.66. These are software display bands. The legacy `confidence` value is twice the absolute distance from 0.5. It does not measure clinical certainty. The clinician page omits it. Neither the checkpoint nor the mock provides feature rankings. Mock version 1.2.0-mock uses increasing age terms bounded by score clipping. This is a software fixture.

## 4. Quality and release criteria

- Keep unscoped population reports, bulk actions, external hospital integrations without local assignment mapping and administration restricted to administrators. Enforce access on the server independently of UI controls.
- Preserve historical records. Do not expose fabricated explanations or automated clinical advice when reading them.
- Track statement coverage over the whole backend against the 80% target. Report skipped tests, environment and latency conditions. Synthetic and in-process results cannot establish production capacity.
- For real-data research, document provenance, lawful access, ethics review where required, participant-disjoint partitions and training-only preprocessing. Report sensitivity, specificity, calibration and age and sex strata. Before any clinical claim, require independent external validation, neurological review and applicable regulatory approvals. These milestones remain open.
