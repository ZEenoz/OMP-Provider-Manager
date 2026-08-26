from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_runtime_requirements_are_present():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")

    assert "PyYAML" in requirements
    assert "customtkinter" in requirements
    assert "pytest" not in requirements.lower()


def test_example_has_no_real_secret_shape():
    example = (ROOT / "examples" / "models.yml").read_text(encoding="utf-8")

    assert "apiKey: OMP_EXAMPLE_API_KEY" in example
    assert "sk-" not in example


def test_build_scripts_reference_the_entry_point():
    build_ps1 = (ROOT / "build.ps1").read_text(encoding="utf-8")
    assert "main.py" in build_ps1
    assert "--collect-all customtkinter" in build_ps1
    assert "build.ps1" in (ROOT / "build.bat").read_text(encoding="utf-8")

