# Manual security checks

The existing security scripts were moved from `pentest/scripts/` into this directory. They are intended for explicit, authorized testing in a controlled environment and are not part of the ordinary application startup or automated unit-test workflow. Review the target and prerequisites before any execution. They were not executed during the repository reorganization.

The Python script is named `authentication_check.py` rather than `test_authentication.py` to avoid incidental collection by default pytest discovery.
