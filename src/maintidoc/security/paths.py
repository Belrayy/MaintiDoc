from pathlib import Path


def resolve_under_root(path: str | Path, root: str | Path) -> Path:
    root_path = Path(root).expanduser().resolve()
    candidate = Path(path).expanduser()
    if candidate.is_absolute():
        resolved = candidate.resolve()
    else:
        cwd_candidate = (Path.cwd() / candidate).resolve()
        resolved = (
            cwd_candidate
            if cwd_candidate.is_relative_to(root_path)
            else (root_path / candidate).resolve()
        )
    if not resolved.is_relative_to(root_path):
        raise PermissionError("chemin hors du répertoire autorisé")
    return resolved


def resolve_records_path(records_path: str | Path, root: str | Path) -> Path:
    resolved = resolve_under_root(records_path, root)
    if resolved.suffix.lower() != ".jsonl":
        raise ValueError("le fichier de records doit être JSONL")
    if not resolved.is_file():
        raise FileNotFoundError(resolved)
    return resolved


def resolve_asset_path(asset_path: str | Path, root: str | Path) -> Path:
    resolved = resolve_under_root(asset_path, root)
    if not resolved.is_file():
        raise FileNotFoundError(resolved)
    return resolved
