from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Distinct Simplified Chinese glyphs stored as code points so this test file
# itself does not introduce those characters into the repository scan.
SIMPLIFIED_ONLY = {
    chr(code)
    for code in (
        0x56FD, 0x94F6, 0x6C47, 0x4E3A, 0x8FD9, 0x4EEC, 0x8BF4, 0x5BF9, 0x65F6,
        0x4F1A, 0x5F00, 0x5173, 0x65E0, 0x4E0E, 0x4E1C, 0x8F66, 0x95E8, 0x89C1,
        0x957F, 0x53D1, 0x73B0, 0x7ECF, 0x8FC7, 0x8FD8, 0x8FDB, 0x4ECE, 0x5E94,
        0x5F53, 0x6837, 0x70B9, 0x5C06, 0x5B9E, 0x52A8, 0x4EA7, 0x4E1A, 0x52A1,
        0x5458, 0x95EE, 0x9898, 0x8BA4, 0x8BC6, 0x522B, 0x4E49, 0x4F53, 0x6C14,
        0x7535, 0x8111, 0x7F51, 0x8F6F, 0x6570, 0x636E, 0x4F20, 0x663E, 0x5907,
        0x8BBE, 0x56FE, 0x5E93, 0x4E70, 0x5356, 0x4EF7, 0x8BE2, 0x8BF7, 0x9009,
        0x62E9, 0x9519, 0x8BEF, 0x4E07, 0x4E48, 0x4E91, 0x4E92, 0x8054, 0x4E13,
        0x4E1A, 0x4E1B, 0x4E1D, 0x4E22, 0x4E24, 0x4E25, 0x4E27, 0x4E30, 0x4E34,
        0x4E3D, 0x4E3E, 0x4E4C, 0x4E50, 0x4E54, 0x4E60, 0x4E61, 0x4E66, 0x4E70,
        0x4E71, 0x4E89, 0x4E9A, 0x4EA9, 0x4EB2, 0x4EB5, 0x4EBF, 0x4EC5, 0x4ED1,
        0x4ED3, 0x4EEA, 0x4F17, 0x4F18, 0x4F19, 0x4F1E, 0x4F1F, 0x4F20, 0x4F24,
        0x4F26, 0x4F2A, 0x4F59, 0x4F63, 0x4FA0, 0x4FA3, 0x4FA5, 0x4FA6, 0x4FA7,
        0x4FA8, 0x4FA9, 0x4FAA, 0x4FAC, 0x4FAD, 0x4FAE, 0x4FAF, 0x4FB6, 0x4FE3,
        0x4FE6, 0x4FE8, 0x4FE9, 0x4FEA, 0x4FED, 0x503A, 0x503E, 0x507F, 0x50A8,
        0x5151, 0x515A, 0x5170, 0x5174, 0x5179, 0x517B, 0x517D, 0x5185, 0x5188,
        0x518C, 0x5199, 0x519B, 0x519C, 0x51AF, 0x51B2, 0x51B3, 0x51B5, 0x51BB,
        0x51C0, 0x51C4, 0x51C9, 0x51CC, 0x51CF, 0x51D1, 0x51E4, 0x51EB, 0x51ED,
        0x51EF, 0x51FB, 0x51FF, 0x520D, 0x5212, 0x5218, 0x5219, 0x521A, 0x521B,
        0x5220, 0x522B, 0x522E,
    )
}

# Japanese shinjitai that overlap Simplified glyphs.
JAPANESE_OVERLAP = {chr(code) for code in (0x56FD, 0x4F1A, 0x4F53, 0x6C17, 0x6570, 0x5185)}

REQUIRED_DOCS = [
    ROOT / "README.md",
    ROOT / "README.zh-TW.md",
    ROOT / "doc" / "en-US.md",
    ROOT / "doc" / "zh-TW.md",
    ROOT / "doc" / "ja-JP.md",
    ROOT / "LICENSE",
]


def test_required_docs_exist_and_are_not_stubs():
    for path in REQUIRED_DOCS:
        assert path.is_file(), path
        text = path.read_text(encoding="utf-8")
        assert len(text) > 80, path
    assert not (ROOT / "doc" / "zh-CN.md").exists()
    zh = (ROOT / "doc" / "zh-TW.md").read_text(encoding="utf-8")
    en = (ROOT / "doc" / "en-US.md").read_text(encoding="utf-8")
    assert "--timeout" in zh and "--log-file" in zh
    assert "UTC+8" in zh and "Decimal" in zh
    assert "--timeout" in en and "013" in en
    ja = (ROOT / "doc" / "ja-JP.md").read_text(encoding="utf-8")
    assert "--timeout" in ja and "013" in ja


def test_no_simplified_chinese_in_repo_text():
    skip_dirs = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
    offenders = []
    for path in ROOT.rglob("*"):
        if any(part in skip_dirs for part in path.parts):
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() not in {
            ".py",
            ".md",
            ".txt",
            ".yml",
            ".yaml",
            ".csv",
            ".html",
            ".jsonp",
            ".toml",
        }:
            continue
        text = path.read_text(encoding="utf-8")
        found = sorted({ch for ch in text if ch in SIMPLIFIED_ONLY})
        if path.name == "ja-JP.md":
            found = [ch for ch in found if ch not in JAPANESE_OVERLAP]
        if found:
            offenders.append(f"{path.relative_to(ROOT)}: {''.join(found)}")
    assert offenders == []
