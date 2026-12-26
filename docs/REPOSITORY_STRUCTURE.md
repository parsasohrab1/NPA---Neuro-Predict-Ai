# Repository organization

## Phase 1 — documentation

Documentation, report files, patent drawings, investor material and documentation images have been grouped under `docs/`. The prior root README is preserved as the original detailed SRS under `docs/requirements/`. The existing `docs/ADR/` directory is retained. The two distinct model training guides are both preserved.

### Follow-up phases

- Phase 2 below organizes standalone startup, data, backup and maintenance scripts; verify platform-specific execution before release.
- Phase 3 below consolidates infrastructure configuration while keeping incompatible Kubernetes profiles isolated. Phase 4 below consolidates the Alembic configuration and inspects the migration graph; actual database state still requires verification.
- Reconcile missing `frontend/` and `admin-dashboard/` references in Compose, CI and deployment scripts. Do not substitute the standalone research dashboard for the original application without verifying interfaces and deployment requirements.
- Review provenance, licensing, sensitivity and retention of data/model artifacts; do not move or delete clinical data or checkpoints without explicit verification.
- Run the full applicable test suite after runtime changes.

## Relocation map (phase 1)

| Previous path | New path |
| --- | --- |
| `100K_PATIENTS_SUMMARY.md` | `docs/reports/100K_PATIENTS_SUMMARY.md` |
| `3d visualization.jpg` | `docs/assets/3d visualization.jpg` |
| `BACKEND_FIX_SUMMARY.md` | `docs/troubleshooting/BACKEND_FIX_SUMMARY.md` |
| `BACKEND_RESTART_INSTRUCTIONS.md` | `docs/deployment/BACKEND_RESTART_INSTRUCTIONS.md` |
| `backend/docs/CLINICAL_VALIDATION_GUIDE.md` | `docs/clinical/CLINICAL_VALIDATION_GUIDE.md` |
| `backend/docs/DATA_FUSION_DL_MODEL.md` | `docs/ai-ml/DATA_FUSION_DL_MODEL.md` |
| `backend/docs/DATA_FUSION_METHOD_DOCUMENTATION.md` | `docs/ai-ml/DATA_FUSION_METHOD_DOCUMENTATION.md` |
| `backend/docs/DATABASE_INDEXES.md` | `docs/development/database/DATABASE_INDEXES.md` |
| `backend/docs/IMPLEMENTATION_STATUS.md` | `docs/reports/IMPLEMENTATION_STATUS.md` |
| `backend/docs/MODEL_TRAINING_GUIDE.md` | `docs/ai-ml/backend/MODEL_TRAINING_GUIDE.md` |
| `backend/docs/N_PLUS_1_QUERY_FIX.md` | `docs/development/database/N_PLUS_1_QUERY_FIX.md` |
| `backend/docs/PATENT_DOCUMENTATION_TEMPLATE.md` | `docs/patent/PATENT_DOCUMENTATION_TEMPLATE.md` |
| `backend/docs/PATENT_READINESS_SUMMARY.md` | `docs/patent/PATENT_READINESS_SUMMARY.md` |
| `backend/docs/PREPROCESSING_CHECKPOINTS.md` | `docs/ai-ml/PREPROCESSING_CHECKPOINTS.md` |
| `backend/docs/TECHNICAL_ALGORITHM_DOCUMENTATION.md` | `docs/ai-ml/TECHNICAL_ALGORITHM_DOCUMENTATION.md` |
| `backend/docs/TRAINING_GUIDE.md` | `docs/ai-ml/TRAINING_GUIDE.md` |
| `backend/docs/TRAINING_IMPLEMENTATION_FA.md` | `docs/ai-ml/TRAINING_IMPLEMENTATION_FA.md` |
| `backend/docs/XAI_IMPLEMENTATION_GUIDE.md` | `docs/ai-ml/XAI_IMPLEMENTATION_GUIDE.md` |
| `backend/docs/XAI_PATENT_CLAIM_3.md` | `docs/patent/XAI_PATENT_CLAIM_3.md` |
| `CLASSIFICATION_100K_PATIENTS.md` | `docs/ai-ml/CLASSIFICATION_100K_PATIENTS.md` |
| `CREATE_ADMIN_SIMPLE.md` | `docs/user-guides/CREATE_ADMIN_SIMPLE.md` |
| `DASHBOARD_USAGE_GUIDE.md` | `docs/user-guides/DASHBOARD_USAGE_GUIDE.md` |
| `DATA_FUSION_IMPLEMENTATION_SUMMARY.md` | `docs/reports/DATA_FUSION_IMPLEMENTATION_SUMMARY.md` |
| `DATA_FUSION_PATENT_DOCUMENTATION.md` | `docs/patent/DATA_FUSION_PATENT_DOCUMENTATION.md` |
| `DATA_LOADING_FIX.md` | `docs/troubleshooting/DATA_LOADING_FIX.md` |
| `DATABASE_MIGRATION_FIX.md` | `docs/troubleshooting/DATABASE_MIGRATION_FIX.md` |
| `deepseek_mermaid_20251103_885cc3.png` | `docs/assets/deepseek_mermaid_20251103_885cc3.png` |
| `DISEASE_TRACKING_FIX.md` | `docs/troubleshooting/DISEASE_TRACKING_FIX.md` |
| `docs/A11Y_SEO_PERFORMANCE_FA.md` | `docs/development/A11Y_SEO_PERFORMANCE_FA.md` |
| `docs/ACCESSIBILITY.md` | `docs/development/ACCESSIBILITY.md` |
| `docs/admin_dashboard_requirements.md` | `docs/requirements/admin_dashboard_requirements.md` |
| `docs/AI_ML_OPTIMIZATION_PLAN.md` | `docs/ai-ml/AI_ML_OPTIMIZATION_PLAN.md` |
| `docs/API_CONTRACTS_AND_ERROR_HANDLING_FA.md` | `docs/api/API_CONTRACTS_AND_ERROR_HANDLING_FA.md` |
| `docs/API_EXAMPLES.md` | `docs/api/API_EXAMPLES.md` |
| `docs/API_REFERENCE_FA.md` | `docs/api/API_REFERENCE_FA.md` |
| `docs/API_STANDARDS_AND_VERSIONING_FA.md` | `docs/api/API_STANDARDS_AND_VERSIONING_FA.md` |
| `docs/API.md` | `docs/api/API.md` |
| `docs/ARCHITECTURE_TECH_FA.md` | `docs/architecture/ARCHITECTURE_TECH_FA.md` |
| `docs/ARCHITECTURE.md` | `docs/architecture/ARCHITECTURE.md` |
| `docs/AUTHN_AUTHZ_SESSIONS_FA.md` | `docs/security/AUTHN_AUTHZ_SESSIONS_FA.md` |
| `docs/BACKUP_RECOVERY_RPO_RTO_FA.md` | `docs/deployment/BACKUP_RECOVERY_RPO_RTO_FA.md` |
| `docs/BUSINESS_GOALS_AND_KPIS_FA.md` | `docs/business/BUSINESS_GOALS_AND_KPIS_FA.md` |
| `docs/CAPACITY_RELEASE_RISKS_DEPENDENCIES_FA.md` | `docs/business/CAPACITY_RELEASE_RISKS_DEPENDENCIES_FA.md` |
| `docs/CICD_AND_DEPLOY_STRATEGIES_FA.md` | `docs/deployment/CICD_AND_DEPLOY_STRATEGIES_FA.md` |
| `docs/COMPLIANCE_DOCUMENTATION.md` | `docs/regulatory/COMPLIANCE_DOCUMENTATION.md` |
| `docs/DASHBOARD_ARCHITECTURE_FA.md` | `docs/architecture/DASHBOARD_ARCHITECTURE_FA.md` |
| `docs/DATA_AND_DATABASE_FA.md` | `docs/development/DATA_AND_DATABASE_FA.md` |
| `docs/DATA_RETENTION_DELETION_ANONYMIZATION_FA.md` | `docs/security/DATA_RETENTION_DELETION_ANONYMIZATION_FA.md` |
| `docs/data_use/DATA_USE_APPLICATIONS.md` | `docs/clinical/data-use/DATA_USE_APPLICATIONS.md` |
| `docs/DEPLOYMENT_GUIDE_FA.md` | `docs/deployment/DEPLOYMENT_GUIDE_FA.md` |
| `docs/DEVELOPER_GUIDE_FA.md` | `docs/development/DEVELOPER_GUIDE_FA.md` |
| `docs/DEVELOPER_GUIDE.md` | `docs/development/DEVELOPER_GUIDE.md` |
| `docs/DEVOPS_AND_INFRA_FA.md` | `docs/deployment/DEVOPS_AND_INFRA_FA.md` |
| `docs/DISEASE_FEATURES_FA.md` | `docs/clinical/DISEASE_FEATURES_FA.md` |
| `docs/DOCKER_PRODUCTION.md` | `docs/deployment/DOCKER_PRODUCTION.md` |
| `docs/ENCRYPTION_AND_SECRETS_FA.md` | `docs/security/ENCRYPTION_AND_SECRETS_FA.md` |
| `docs/ENV_SETUP_GUIDE_FA.md` | `docs/development/ENV_SETUP_GUIDE_FA.md` |
| `docs/ENVIRONMENTS_AND_IAC_FA.md` | `docs/deployment/ENVIRONMENTS_AND_IAC_FA.md` |
| `docs/EXTERNAL_SERVICES_FA.md` | `docs/api/EXTERNAL_SERVICES_FA.md` |
| `docs/FDA_510K_CHECKLIST.md` | `docs/regulatory/FDA/FDA_510K_CHECKLIST.md` |
| `docs/FDA_510K_Device_Description.md` | `docs/regulatory/FDA/FDA_510K_Device_Description.md` |
| `docs/FDA_510K_QUICK_START.md` | `docs/regulatory/FDA/FDA_510K_QUICK_START.md` |
| `docs/FDA_510K_README.md` | `docs/regulatory/FDA/FDA_510K_README.md` |
| `docs/FDA_510K_SUBMISSION_GUIDE.md` | `docs/regulatory/FDA/FDA_510K_SUBMISSION_GUIDE.md` |
| `docs/FIROOZGAR_DATASET.md` | `docs/clinical/FIROOZGAR_DATASET.md` |
| `docs/FRONTEND_DESIGN_SYSTEM_FA.md` | `docs/development/FRONTEND_DESIGN_SYSTEM_FA.md` |
| `docs/FRONTEND_STATE_ROUTING_CACHE_FA.md` | `docs/development/FRONTEND_STATE_ROUTING_CACHE_FA.md` |
| `docs/FUNCTIONAL_REQUIREMENTS_FA.md` | `docs/requirements/FUNCTIONAL_REQUIREMENTS_FA.md` |
| `docs/HL7V2_INTEGRATION.md` | `docs/api/HL7V2_INTEGRATION.md` |
| `docs/INCIDENT_RESPONSE_AND_POSTMORTEM_FA.md` | `docs/deployment/INCIDENT_RESPONSE_AND_POSTMORTEM_FA.md` |
| `docs/INFRASTRUCTURE_SETUP_COMPLETE.md` | `docs/deployment/INFRASTRUCTURE_SETUP_COMPLETE.md` |
| `docs/INFRASTRUCTURE_SUMMARY.md` | `docs/reports/INFRASTRUCTURE_SUMMARY.md` |
| `docs/INSTALLATION.md` | `docs/user-guides/INSTALLATION.md` |
| `docs/INTEGRATION_GUIDE.md` | `docs/api/INTEGRATION_GUIDE.md` |
| `docs/INTEGRATION_SUMMARY.md` | `docs/reports/INTEGRATION_SUMMARY.md` |
| `docs/INTEGRATION_TESTING.md` | `docs/development/testing/INTEGRATION_TESTING.md` |
| `docs/INTEGRATIONS_FA.md` | `docs/api/INTEGRATIONS_FA.md` |
| `docs/IRB_APPROVAL_PROCESS_FA.md` | `docs/regulatory/IRB/IRB_APPROVAL_PROCESS_FA.md` |
| `docs/IRB_APPROVAL_PROCESS.md` | `docs/regulatory/IRB/IRB_APPROVAL_PROCESS.md` |
| `docs/IRB_IMPLEMENTATION_TRACKER.md` | `docs/regulatory/IRB/IRB_IMPLEMENTATION_TRACKER.md` |
| `docs/IRB_QUICK_REFERENCE.md` | `docs/regulatory/IRB/IRB_QUICK_REFERENCE.md` |
| `docs/IRB_QUICK_START_GUIDE.md` | `docs/regulatory/IRB/IRB_QUICK_START_GUIDE.md` |
| `docs/IRB_VISUAL_ROADMAP.md` | `docs/regulatory/IRB/IRB_VISUAL_ROADMAP.md` |
| `docs/KUBERNETES_DEPLOYMENT_GUIDE.md` | `docs/deployment/KUBERNETES_DEPLOYMENT_GUIDE.md` |
| `docs/longitudinal_reports_phase2_qa.md` | `docs/development/testing/longitudinal_reports_phase2_qa.md` |
| `docs/longitudinal_reports_phase2_spec.md` | `docs/requirements/longitudinal_reports_phase2_spec.md` |
| `docs/longitudinal_tracking_spec.md` | `docs/requirements/longitudinal_tracking_spec.md` |
| `docs/MACRO_ARCHITECTURE_AND_DIAGRAMS_FA.md` | `docs/architecture/MACRO_ARCHITECTURE_AND_DIAGRAMS_FA.md` |
| `docs/MAINTENANCE_AND_UPDATE_PLAN_FA.md` | `docs/deployment/MAINTENANCE_AND_UPDATE_PLAN_FA.md` |
| `docs/MIGRATION_INDEXING_RETENTION_FA.md` | `docs/development/MIGRATION_INDEXING_RETENTION_FA.md` |
| `docs/MODEL_RUNTIME_READINESS.md` | `docs/ai-ml/MODEL_RUNTIME_READINESS.md` |
| `docs/MODEL_TRAINING_GUIDE.md` | `docs/ai-ml/MODEL_TRAINING_GUIDE.md` |
| `docs/MONITORING_ALERTING_CAPACITY_COSTS_FA.md` | `docs/deployment/MONITORING_ALERTING_CAPACITY_COSTS_FA.md` |
| `docs/MONTHS_2_4_INTEGRATION_FA.md` | `docs/business/MONTHS_2_4_INTEGRATION_FA.md` |
| `docs/MVP_SCOPE_AND_PHASES_FA.md` | `docs/business/MVP_SCOPE_AND_PHASES_FA.md` |
| `docs/NON_FUNCTIONAL_REQUIREMENTS_FA.md` | `docs/requirements/NON_FUNCTIONAL_REQUIREMENTS_FA.md` |
| `docs/OBSERVABILITY_LOGS_METRICS_TRACING_FA.md` | `docs/deployment/OBSERVABILITY_LOGS_METRICS_TRACING_FA.md` |
| `docs/OPTIMIZATION_RECOMMENDATIONS.md` | `docs/development/OPTIMIZATION_RECOMMENDATIONS.md` |
| `docs/PATENT_DRAWINGS_GUIDE.md` | `docs/patent/PATENT_DRAWINGS_GUIDE.md` |
| `docs/PATENT_DRAWINGS/COMPLETE_CONVERSION_GUIDE.md` | `docs/patent/drawings/COMPLETE_CONVERSION_GUIDE.md` |
| `docs/PATENT_DRAWINGS/CONVERSION_GUIDE.md` | `docs/patent/drawings/CONVERSION_GUIDE.md` |
| `docs/PATENT_DRAWINGS/Figure_1_System_Architecture.md` | `docs/patent/drawings/Figure_1_System_Architecture.md` |
| `docs/PATENT_DRAWINGS/Figure_2_Neural_Network_Architecture.md` | `docs/patent/drawings/Figure_2_Neural_Network_Architecture.md` |
| `docs/PATENT_DRAWINGS/Figure_3_Data_Fusion_System.md` | `docs/patent/drawings/Figure_3_Data_Fusion_System.md` |
| `docs/PATENT_DRAWINGS/Figure_4_Clinical_Workflow.md` | `docs/patent/drawings/Figure_4_Clinical_Workflow.md` |
| `docs/PATENT_DRAWINGS/FIGURES_SPECIFICATIONS.md` | `docs/patent/drawings/FIGURES_SPECIFICATIONS.md` |
| `docs/PATENT_DRAWINGS/QUICK_START.md` | `docs/patent/drawings/QUICK_START.md` |
| `docs/PATENT_DRAWINGS/README.md` | `docs/patent/drawings/README.md` |
| `docs/PATENT_DRAWINGS/STEP_BY_STEP_TUTORIAL.md` | `docs/patent/drawings/STEP_BY_STEP_TUTORIAL.md` |
| `docs/PENETRATION_TESTING_GUIDE.md` | `docs/security/PENETRATION_TESTING_GUIDE.md` |
| `docs/PERFORMANCE_OPTIMIZATION.md` | `docs/development/PERFORMANCE_OPTIMIZATION.md` |
| `docs/PERFORMANCE_SCALABILITY_SLA_FA.md` | `docs/development/PERFORMANCE_SCALABILITY_SLA_FA.md` |
| `docs/PERFORMANCE_SUMMARY.md` | `docs/reports/PERFORMANCE_SUMMARY.md` |
| `docs/PHASE3_SUMMARY.md` | `docs/reports/PHASE3_SUMMARY.md` |
| `docs/PRIORITIES_SUMMARY.md` | `docs/reports/PRIORITIES_SUMMARY.md` |
| `docs/PRIVACY_POLICY_FA.md` | `docs/security/PRIVACY_POLICY_FA.md` |
| `docs/PRODUCTION_DEPLOYMENT.md` | `docs/deployment/PRODUCTION_DEPLOYMENT.md` |
| `docs/PROJECT_AUDIT_AND_UPDATES_FA.md` | `docs/reports/PROJECT_AUDIT_AND_UPDATES_FA.md` |
| `docs/PROJECT_GAPS_FA.md` | `docs/reports/PROJECT_GAPS_FA.md` |
| `docs/PROJECT_ROADMAP.md` | `docs/business/PROJECT_ROADMAP.md` |
| `docs/PYTORCH_TENSORFLOW_COMPATIBILITY.md` | `docs/ai-ml/PYTORCH_TENSORFLOW_COMPATIBILITY.md` |
| `docs/QUALITY_AND_TESTING_FA.md` | `docs/development/testing/QUALITY_AND_TESTING_FA.md` |
| `docs/QUALITY_CONTROL_3D_ANALYSIS.md` | `docs/clinical/QUALITY_CONTROL_3D_ANALYSIS.md` |
| `docs/QUEUES_SCHEDULING_IDEMPOTENCY_FA.md` | `docs/architecture/QUEUES_SCHEDULING_IDEMPOTENCY_FA.md` |
| `docs/RBAC_FA.md` | `docs/security/RBAC_FA.md` |
| `docs/REAL_COHORT_BENCHMARK.md` | `docs/ai-ml/REAL_COHORT_BENCHMARK.md` |
| `docs/REALTIME_DASHBOARD_IMPLEMENTATION.md` | `docs/development/REALTIME_DASHBOARD_IMPLEMENTATION.md` |
| `docs/REALTIME_STREAMING.md` | `docs/architecture/REALTIME_STREAMING.md` |
| `docs/reports_module_spec.md` | `docs/requirements/reports_module_spec.md` |
| `docs/REQUIREMENTS_INDEX_FA.md` | `docs/requirements/REQUIREMENTS_INDEX_FA.md` |
| `docs/ROADMAP_PRIORITIZATION_STORIES_FA.md` | `docs/business/ROADMAP_PRIORITIZATION_STORIES_FA.md` |
| `docs/RUM_AND_USER_FEEDBACK_FA.md` | `docs/deployment/RUM_AND_USER_FEEDBACK_FA.md` |
| `docs/RUNBOOKS_FA.md` | `docs/deployment/RUNBOOKS_FA.md` |
| `docs/SCALING_AND_INTEGRATION.md` | `docs/architecture/SCALING_AND_INTEGRATION.md` |
| `docs/SECRETS_AND_RATELIMITING_FA.md` | `docs/security/SECRETS_AND_RATELIMITING_FA.md` |
| `docs/SECURITY_AND_QUALITY_IMPROVEMENTS.md` | `docs/security/SECURITY_AND_QUALITY_IMPROVEMENTS.md` |
| `docs/SECURITY_AUDIT_GUIDE.md` | `docs/security/SECURITY_AUDIT_GUIDE.md` |
| `docs/SECURITY_AUDIT_PLAN.md` | `docs/security/SECURITY_AUDIT_PLAN.md` |
| `docs/SECURITY_INFRASTRUCTURE_ROADMAP.md` | `docs/security/SECURITY_INFRASTRUCTURE_ROADMAP.md` |
| `docs/SECURITY_PRIVACY_COMPLIANCE_FA.md` | `docs/security/SECURITY_PRIVACY_COMPLIANCE_FA.md` |
| `docs/SECURITY_TESTING_AND_CSP_FA.md` | `docs/security/SECURITY_TESTING_AND_CSP_FA.md` |
| `docs/SECURITY_UPDATES_REPORT_FA.md` | `docs/security/SECURITY_UPDATES_REPORT_FA.md` |
| `docs/SPRINT_1_2_PLAN_FA.md` | `docs/business/SPRINT_1_2_PLAN_FA.md` |
| `docs/SPRINT_3_4_PLAN_FA.md` | `docs/business/SPRINT_3_4_PLAN_FA.md` |
| `docs/SRS.md` | `docs/requirements/SRS.md` |
| `docs/SUCCESS_CRITERIA_PER_PHASE_FA.md` | `docs/business/SUCCESS_CRITERIA_PER_PHASE_FA.md` |
| `docs/SUPPORT_PLAYBOOK_FA.md` | `docs/user-guides/SUPPORT_PLAYBOOK_FA.md` |
| `docs/TECH_STACK_CHOICES_FA.md` | `docs/architecture/TECH_STACK_CHOICES_FA.md` |
| `docs/TERMS_OF_USE_FA.md` | `docs/regulatory/TERMS_OF_USE_FA.md` |
| `docs/TEST_COVERAGE_AND_DOD_DOR_FA.md` | `docs/development/testing/TEST_COVERAGE_AND_DOD_DOR_FA.md` |
| `docs/TEST_COVERAGE_IMPROVEMENT_PLAN.md` | `docs/development/testing/TEST_COVERAGE_IMPROVEMENT_PLAN.md` |
| `docs/TEST_DATA_FIXTURES_MOCKS_FA.md` | `docs/development/testing/TEST_DATA_FIXTURES_MOCKS_FA.md` |
| `docs/TESTING_GUIDE.md` | `docs/development/testing/TESTING_GUIDE.md` |
| `docs/TESTING_ROADMAP.md` | `docs/development/testing/TESTING_ROADMAP.md` |
| `docs/THIRD_PARTY_LICENSES_FA.md` | `docs/regulatory/THIRD_PARTY_LICENSES_FA.md` |
| `docs/TRL4_READINESS.md` | `docs/regulatory/TRL4_READINESS.md` |
| `docs/TRL5_READINESS.md` | `docs/regulatory/TRL5_READINESS.md` |
| `docs/TROUBLESHOOTING_GUIDE.md` | `docs/troubleshooting/TROUBLESHOOTING_GUIDE.md` |
| `docs/TROUBLESHOOTING_NETWORK_ERRORS.md` | `docs/troubleshooting/TROUBLESHOOTING_NETWORK_ERRORS.md` |
| `docs/USER_GUIDE.md` | `docs/user-guides/USER_GUIDE.md` |
| `docs/USER_PERSONAS_AND_SCENARIOS_FA.md` | `docs/business/USER_PERSONAS_AND_SCENARIOS_FA.md` |
| `docs/VITE_7_UPGRADE_TESTING.md` | `docs/development/testing/VITE_7_UPGRADE_TESTING.md` |
| `docs/WEBHOOKS_AND_ERROR_HANDLING_FA.md` | `docs/api/WEBHOOKS_AND_ERROR_HANDLING_FA.md` |
| `docs/WORKFLOWS_STATUSES_VALIDATION_FA.md` | `docs/requirements/WORKFLOWS_STATUSES_VALIDATION_FA.md` |
| `EXPORT_TO_ILLUSTRATOR_GUIDE.md` | `docs/patent/EXPORT_TO_ILLUSTRATOR_GUIDE.md` |
| `FUSION_REPORT_FIX_SUMMARY.md` | `docs/troubleshooting/FUSION_REPORT_FIX_SUMMARY.md` |
| `GETTING_STARTED.md` | `docs/user-guides/GETTING_STARTED.md` |
| `HOW_TO_START_DASHBOARD.md` | `docs/user-guides/HOW_TO_START_DASHBOARD.md` |
| `images.jpg` | `docs/assets/images.jpg` |
| `IMPORT_100K_SUMMARY.md` | `docs/reports/IMPORT_100K_SUMMARY.md` |
| `IMPORT_SUCCESS_FA.md` | `docs/reports/IMPORT_SUCCESS_FA.md` |
| `IMPROVEMENTS_SUMMARY.md` | `docs/reports/IMPROVEMENTS_SUMMARY.md` |
| `INFRASTRUCTURE_QUICK_START.md` | `docs/deployment/INFRASTRUCTURE_QUICK_START.md` |
| `Investor_Applications/DigiNext_NeuroPredict_Application_Draft.md` | `docs/business/investor-applications/DigiNext_NeuroPredict_Application_Draft.md` |
| `IRB_APPROVAL_START_SUMMARY.md` | `docs/regulatory/IRB/IRB_APPROVAL_START_SUMMARY.md` |
| `LOGIN_INSTRUCTIONS.md` | `docs/user-guides/LOGIN_INSTRUCTIONS.md` |
| `PATENT_APPLICATION_COMPLETE.md` | `docs/patent/PATENT_APPLICATION_COMPLETE.md` |
| `PATENT_DRAWINGS_SUMMARY.md` | `docs/patent/PATENT_DRAWINGS_SUMMARY.md` |
| `PATIENT_IMPORT_SUMMARY.md` | `docs/reports/PATIENT_IMPORT_SUMMARY.md` |
| `PROJECT_SUMMARY.md` | `docs/reports/PROJECT_SUMMARY.md` |
| `QUICK_FIX_LOGIN.md` | `docs/troubleshooting/QUICK_FIX_LOGIN.md` |
| `QUICK_START_FIXED.md` | `docs/user-guides/QUICK_START_FIXED.md` |
| `QUICK_START.txt` | `docs/user-guides/QUICK_START.txt` |
| `README_فایل_جامع.md` | `docs/user-guides/README_فایل_جامع.md` |
| `REAL_DATA_TRAINING_GUIDE.md` | `docs/ai-ml/REAL_DATA_TRAINING_GUIDE.md` |
| `SAMPLE_DATA_AND_3D_BRAIN_UPDATE.md` | `docs/reports/SAMPLE_DATA_AND_3D_BRAIN_UPDATE.md` |
| `SAMPLE_DATA_FIX.md` | `docs/troubleshooting/SAMPLE_DATA_FIX.md` |
| `SECURITY_VULNERABILITIES_REPORT.md` | `docs/security/SECURITY_VULNERABILITIES_REPORT.md` |
| `SRS_100K_PATIENTS_UPDATE.md` | `docs/requirements/SRS_100K_PATIENTS_UPDATE.md` |
| `START_DASHBOARD_STEPS.md` | `docs/user-guides/START_DASHBOARD_STEPS.md` |
| `STATUS.md` | `docs/reports/STATUS.md` |
| `TROUBLESHOOTING_404.md` | `docs/troubleshooting/TROUBLESHOOTING_404.md` |
| `UPDATE_REVIEW_REPORT_FA.md` | `docs/reports/UPDATE_REVIEW_REPORT_FA.md` |
| `خلاصه_بررسی_به_روزرسانی.md` | `docs/reports/خلاصه_بررسی_به_روزرسانی.md` |
| `فایل‌های_باقی‌مانده.txt` | `docs/reports/فایل‌های_باقی‌مانده.txt` |
| `نیازمندی‌ها_و_اولویت‌های_پیاده‌سازی.md` | `docs/requirements/نیازمندی‌ها_و_اولویت‌های_پیاده‌سازی.md` |

The FDA index retains 24 pending document names as plain text rather than links to files that do not yet exist.

The original root README content is retained at `docs/requirements/ORIGINAL_README_SRS.md`; `README.md` remains the project entry point.

## Phase 2 — standalone automation

Standalone root and loose backend scripts are organized by purpose; existing backend training, migration and worker script paths remain unchanged. Two scheduled backup compatibility wrappers retain their old paths. The two former `start_dashboard_simple.ps1` implementations have distinct names. The manual security scripts were moved, not run. The existing legacy dashboard prerequisites remain unresolved, so launchers are guarded where practical and not treated as a replacement for the independent dashboard.

| Previous path | New path |
| --- | --- |
| `backend/check_db.py` | `backend/scripts/database/check_db.py` |
| `backend/create_admin_simple.py` | `backend/scripts/admin/create_admin_simple.py` |
| `backend/create_sample_data.py` | `backend/scripts/data/create_sample_data.py` |
| `backend/quick_create_admin.py` | `backend/scripts/admin/quick_create_admin.py` |
| `backend/quick_login.py` | `backend/scripts/admin/quick_login.py` |
| `backend/start_backend_fixed.ps1` | `backend/scripts/startup/start_backend_fixed.ps1` |
| `create_admin_user.ps1` | `scripts/database/create_admin_user.ps1` |
| `create_full_backup.ps1` | `scripts/backup/create_full_backup.ps1` |
| `data generator script` | `scripts/data/generate_synthetic_neuro_dataset.py` |
| `generate_100k_patients.py` | `scripts/data/generate_100k_patients.py` |
| `launch_with_data.ps1` | `scripts/startup/launch_with_data.ps1` |
| `pentest/scripts/automated_security_scan.sh` | `tests/security/manual/automated_security_scan.sh` |
| `pentest/scripts/test_authentication.py` | `tests/security/manual/authentication_check.py` |
| `restart_backend_quick.ps1` | `scripts/startup/restart_backend_quick.ps1` |
| `scripts/backup_postgres_scheduled.ps1` | `scripts/backup/backup_postgres_scheduled.ps1` |
| `scripts/backup_postgres_scheduled.sh` | `scripts/backup/backup_postgres_scheduled.sh` |
| `scripts/check_ml_dependencies.py` | `scripts/utilities/check_ml_dependencies.py` |
| `scripts/create_docker_secrets.ps1` | `scripts/security/create_docker_secrets.ps1` |
| `scripts/create_docker_secrets.sh` | `scripts/security/create_docker_secrets.sh` |
| `scripts/export_mermaid_to_illustrator.ps1` | `scripts/utilities/export_mermaid_to_illustrator.ps1` |
| `scripts/export_mermaid_to_illustrator.sh` | `scripts/utilities/export_mermaid_to_illustrator.sh` |
| `scripts/fix_security_vulnerabilities.ps1` | `scripts/security/fix_security_vulnerabilities.ps1` |
| `scripts/fix_security_vulnerabilities.sh` | `scripts/security/fix_security_vulnerabilities.sh` |
| `scripts/fix_vite_vulnerabilities.ps1` | `scripts/security/fix_vite_vulnerabilities.ps1` |
| `scripts/generate_patent_diagrams.ps1` | `scripts/utilities/generate_patent_diagrams.ps1` |
| `scripts/generate_patent_diagrams.sh` | `scripts/utilities/generate_patent_diagrams.sh` |
| `scripts/mermaid_to_illustrator.js` | `scripts/utilities/mermaid_to_illustrator.js` |
| `scripts/README_EXPORT_SCRIPTS.md` | `scripts/utilities/README_EXPORT_SCRIPTS.md` |
| `scripts/start_dashboard_simple.ps1` | `scripts/startup/start_dashboard_simple.ps1` |
| `scripts/start_dashboard.ps1` | `scripts/startup/start_dashboard.ps1` |
| `scripts/start_dashboard.sh` | `scripts/startup/start_dashboard.sh` |
| `scripts/test_vite_upgrade.sh` | `scripts/security/test_vite_upgrade.sh` |
| `setup.ps1` | `scripts/setup/setup.ps1` |
| `setup.sh` | `scripts/setup/setup.sh` |
| `start_admin_dashboard_full.ps1` | `scripts/startup/start_admin_dashboard_full.ps1` |
| `start_backend.ps1` | `scripts/startup/start_backend.ps1` |
| `start_dashboard_simple.ps1` | `scripts/startup/start_dashboard_local.ps1` |
| `start_full_dashboard.ps1` | `scripts/startup/start_full_dashboard.ps1` |
| `راه‌اندازی_داشبورد_جامع.bat` | `scripts/startup/راه‌اندازی_داشبورد_جامع.bat` |
| `راه‌اندازی_داشبورد_جامع.ps1` | `scripts/startup/راه‌اندازی_داشبورد_جامع.ps1` |

PowerShell and Windows batch files require Windows validation. Do not execute backup, credential, administrative, data-generation or security scripts without reviewing their effects. Rotate existing exposed development credentials before production use.

## Phase 3 — infrastructure layout

The existing CD manifest set remains at `infra/k8s/`. The incompatible older profile moves to `infra/k8s/legacy/`, not merged. Monitoring and reverse-proxy configuration move inside `infra/`, preserving standalone Compose relative mounts and configuration contents except for removing a duplicate Alertmanager key. Its last/effective recipient is retained, and the previous duplicate is commented for review. The root Compose files remain stable; CI and documentation references are updated. No cloud resources, Kubernetes workloads, data volumes, Terraform state or deployed services were modified.

| Previous path | New path |
| --- | --- |
| `k8s/configmap.yaml` | `infra/k8s/legacy/configmap.yaml` |
| `k8s/deployment-backend.yaml` | `infra/k8s/legacy/deployment-backend.yaml` |
| `k8s/deployment-database.yaml` | `infra/k8s/legacy/deployment-database.yaml` |
| `k8s/ingress.yaml` | `infra/k8s/legacy/ingress.yaml` |
| `k8s/namespace.yaml` | `infra/k8s/legacy/namespace.yaml` |
| `k8s/pdb.yaml` | `infra/k8s/legacy/pdb.yaml` |
| `k8s/README.md` | `infra/k8s/legacy/README.md` |
| `k8s/secrets.yaml.example` | `infra/k8s/legacy/secrets.yaml.example` |
| `monitoring/alertmanager/alertmanager.yml` | `infra/monitoring/alertmanager/alertmanager.yml` |
| `monitoring/alertmanager/config.yml` | `infra/monitoring/alertmanager/config.yml` |
| `monitoring/alerts/backend_alerts.yml` | `infra/monitoring/alerts/backend_alerts.yml` |
| `monitoring/alerts/database_alerts.yml` | `infra/monitoring/alerts/database_alerts.yml` |
| `monitoring/docker-compose.monitoring.yml` | `infra/monitoring/docker-compose.monitoring.yml` |
| `monitoring/grafana/dashboards/dashboard.yml` | `infra/monitoring/grafana/dashboards/dashboard.yml` |
| `monitoring/grafana/dashboards/neuropredict_overview.json` | `infra/monitoring/grafana/dashboards/neuropredict_overview.json` |
| `monitoring/grafana/dashboards/system-overview.json` | `infra/monitoring/grafana/dashboards/system-overview.json` |
| `monitoring/grafana/datasources/prometheus.yml` | `infra/monitoring/grafana/datasources/prometheus.yml` |
| `monitoring/logstash/config/logstash.yml` | `infra/monitoring/logstash/config/logstash.yml` |
| `monitoring/logstash/pipeline/logstash.conf` | `infra/monitoring/logstash/pipeline/logstash.conf` |
| `monitoring/loki/config.yml` | `infra/monitoring/loki/config.yml` |
| `monitoring/prometheus-advanced.yml` | `infra/monitoring/prometheus-advanced.yml` |
| `monitoring/prometheus.yml` | `infra/monitoring/prometheus.yml` |
| `monitoring/prometheus/alerts.yml` | `infra/monitoring/prometheus/alerts.yml` |
| `monitoring/prometheus/prometheus.yml` | `infra/monitoring/prometheus/prometheus.yml` |
| `monitoring/promtail/config.yml` | `infra/monitoring/promtail/config.yml` |
| `nginx/nginx.conf` | `infra/nginx/nginx.conf` |

The [offline validator](../infra/scripts/validate_layout.py) checks selected YAML/JSON structure, manifest identities, selectors and tracked configuration mounts. Both Kubernetes profiles have externally required resources and the current full-stack source projects remain absent; review warnings rather than treating static checks as a deployment guarantee.

## Phase 4 — Alembic configuration

The sole active Alembic setup is `backend/alembic.ini` and `backend/alembic/`. Root scaffold files had no tracked revisions and are archived as inert text (the archived connection URL is removed). All seven historical backend revision files and their IDs are unchanged. The backend configuration resolves paths from its own location and selects an explicit database URL instead of a default connection. The standard-library history validator and URL-selection tests do not connect to a database.

| Previous path | New path |
| --- | --- |
| `alembic.ini` | `docs/archive/alembic-root/alembic.ini.txt` |
| `alembic/env.py` | `docs/archive/alembic-root/env.py.txt` |
| `alembic/README` | `docs/archive/alembic-root/README.original.txt` |
| `alembic/script.py.mako` | `docs/archive/alembic-root/script.py.mako.txt` |

The graph has two roots and one merged head. The existing two over-length revision identifiers and missing base-table bootstrap are documented in the [canonical migration guide](../backend/alembic/README.md). Live database history, version table width and actual upgrade/downgrade behavior remain unverified. No migrations or stamps were run.

## Phase 5 — standalone dashboard

The standalone dashboard keeps its entry HTML and npm/Worker configuration at its project root. Source, fixtures, styles, assets, build scripts and tests have distinct paths. All dashboard data JavaScript, the app and Worker template remain byte-for-byte unchanged. The portable builder fixes literal backslash-n characters around the inline CSS, embeds the same assets and script order, and emits both outputs under `dist/`. The prior root HTML is a different snapshot and is preserved byte-for-byte in the archive, not used as the current release.

| Previous path | New path |
| --- | --- |
| `neuro-dashboard-v2/app.js` | `neuro-dashboard-v2/src/app.js` |
| `neuro-dashboard-v2/import.js` | `neuro-dashboard-v2/src/components/import.js` |
| `neuro-dashboard-v2/data.js` | `neuro-dashboard-v2/src/data/data.js` |
| `neuro-dashboard-v2/synthetic.js` | `neuro-dashboard-v2/src/data/synthetic.js` |
| `neuro-dashboard-v2/voice.js` | `neuro-dashboard-v2/src/data/voice.js` |
| `neuro-dashboard-v2/mri-preview.js` | `neuro-dashboard-v2/src/data/mri-preview.js` |
| `neuro-dashboard-v2/style.css` | `neuro-dashboard-v2/src/styles/style.css` |
| `neuro-dashboard-v2/worker.template.js` | `neuro-dashboard-v2/src/worker/worker.template.js` |
| `neuro-dashboard-v2/brand.svg` | `neuro-dashboard-v2/assets/brand.svg` |
| `neuro-dashboard-v2/build.py` | `neuro-dashboard-v2/scripts/build.py` |
| `neuro-dashboard-v2/build_voice.py` | `neuro-dashboard-v2/scripts/build_voice.py` |
| `neuro-dashboard-v2/test.cjs` | `neuro-dashboard-v2/tests/dashboard.test.cjs` |
| `neuro-dashboard-v2/worker.js` | `neuro-dashboard-v2/dist/worker.js` |
| `neuropredict-dashboard.html` | `neuro-dashboard-v2/archive/neuropredict-dashboard.html` |

The current offline package is [neuro-dashboard-v2/dist/neuropredict-dashboard.html](../neuro-dashboard-v2/dist/neuropredict-dashboard.html). Dependency versions are locked; a dedicated dashboard CI workflow builds and tests independently without deploying. The original OpenNeuro raw directory remains ignored and the preparation scripts are not executed by the build. The absent legacy `frontend/` and `admin-dashboard/` projects remain a separate unresolved issue. See the [dashboard README](../neuro-dashboard-v2/README.md).

## Phase 6 — data and model inventory

The project’s provenance correction identifies the formerly named `real_data/` and `large_dataset/real/` fixtures as generated, not verified patient records. The following directories move without changing any of their 140 existing blobs (including both large complete exports and batches). No patient rows, raw MRI, model weights or drift-state internals were inspected or modified. The [catalog](../data/catalog.json) records the historical aliases, Git blob IDs and sizes.

| Previous prefix | New prefix |
| --- | --- |
| `data/data/` | `data/synthetic/samples/` |
| `data/real_data/` | `data/synthetic/research_inspired/` |
| `data/large_dataset/synthetic/` | `data/synthetic/large/generated/` |
| `data/large_dataset/real/` | `data/synthetic/large/research_inspired/` |

Seven preparation utilities move to `data/scripts/`; `data/download_real_data.py` becomes `data/scripts/generate_research_inspired.py` because it generates examples. The mixed collection utility now writes to ignored `data/local/collection/` by default rather than the tracked simulated fixtures. Generated visualizations go to `data/local/visualizations/`. The legacy training utility defaults its new experimental outputs to ignored `models/local/real_data_trained/` and rejects its activation flag for known generated/mixed collection inputs. The raw research directory, QC report, registry, laboratory artifacts and historical validation evidence retain their paths and bytes. Historical model evidence continues to cite its original source path; resolve it through the catalog, not by rewriting measured evidence. A new offline metadata check validates the catalog and registry/evidence references without loading datasets/checkpoints. The legacy full-stack deployment and database-specific testing remain unresolved. No clinical collection, import, training, validation or deployment was executed.
