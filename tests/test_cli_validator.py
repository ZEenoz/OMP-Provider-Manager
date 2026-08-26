from types import SimpleNamespace

from omp_manager.cli_validator import validate_omp_cli


def test_cli_validator_reports_version():
    result = validate_omp_cli(
        which=lambda name: "C:/tools/omp.cmd",
        runner=lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout="omp 1.2.3\n", stderr=""
        ),
    )

    assert result.status == "available"
    assert result.version_output == "omp 1.2.3"


def test_cli_validator_handles_missing_omp():
    result = validate_omp_cli(which=lambda name: None)

    assert result.status == "not_found"
    assert "PATH" in result.message


def test_cli_validator_handles_nonzero_exit():
    result = validate_omp_cli(
        which=lambda name: "omp",
        runner=lambda *args, **kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="bad install"
        ),
    )

    assert result.status == "failed"
    assert "bad install" in result.message
