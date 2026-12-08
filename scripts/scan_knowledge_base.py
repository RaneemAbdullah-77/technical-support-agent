import hashlib
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select

from tech_support.infrastructure.database.connection import SessionLocal
from tech_support.infrastructure.database.models import KnowledgeBaseAsset

SOURCE_DIRECTORY = Path(r"D:\AI\i-fikra\01 PDLC Documentation")

BATCH_SIZE = 500


def calculate_sha256(file_path: Path) -> str:
    digest = hashlib.sha256()

    with file_path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def main():
    if not SOURCE_DIRECTORY.is_dir():
        raise FileNotFoundError(
            f"Knowledge base directory not found: {SOURCE_DIRECTORY}"
        )

    if SessionLocal is None:
        raise RuntimeError("Database is not configured.")

    print("Scanning source directory...", flush=True)

    files = sorted(
        path.resolve() for path in SOURCE_DIRECTORY.rglob("*") if path.is_file()
    )

    total = len(files)

    print(f"Discovered files: {total}", flush=True)

    added = 0
    updated = 0
    unchanged = 0
    deleted = 0

    with SessionLocal() as db:
        existing_assets = db.scalars(select(KnowledgeBaseAsset)).all()

        assets_by_path = {asset.source_path: asset for asset in existing_assets}

        current_paths = set()

        for index, file_path in enumerate(files, start=1):
            source_path = str(file_path)
            current_paths.add(source_path)

            try:
                stat = file_path.stat()
                file_hash = calculate_sha256(file_path)

                modified_at = datetime.fromtimestamp(
                    stat.st_mtime,
                    tz=timezone.utc,
                )

                extension = file_path.suffix.lower() or "[none]"

                asset = assets_by_path.get(source_path)

                if asset is None:
                    asset = KnowledgeBaseAsset(
                        source_path=source_path,
                        file_name=file_path.name,
                        extension=extension,
                        size_bytes=stat.st_size,
                        file_hash=file_hash,
                        modified_at=modified_at,
                        processing_status="Pending",
                    )

                    db.add(asset)
                    added += 1

                elif asset.file_hash != file_hash:
                    asset.file_name = file_path.name
                    asset.extension = extension
                    asset.size_bytes = stat.st_size
                    asset.file_hash = file_hash
                    asset.modified_at = modified_at
                    asset.processing_status = "Pending"
                    asset.error_message = None

                    updated += 1

                else:
                    unchanged += 1

                    if asset.processing_status == "Deleted":
                        asset.processing_status = "Pending"

                if index % BATCH_SIZE == 0:
                    db.commit()

                    print(
                        f"Progress: {index}/{total} | "
                        f"Added: {added} | "
                        f"Updated: {updated} | "
                        f"Unchanged: {unchanged}",
                        flush=True,
                    )

            except Exception as exc:
                db.rollback()
                raise RuntimeError(f"Failed to inventory: {file_path}") from exc

        for asset in existing_assets:
            if asset.source_path not in current_paths:
                if asset.processing_status != "Deleted":
                    asset.processing_status = "Deleted"
                    deleted += 1

        db.commit()

    print("\n========== INVENTORY SUMMARY ==========")
    print("Files discovered:", total)
    print("Added:", added)
    print("Updated:", updated)
    print("Unchanged:", unchanged)
    print("Deleted:", deleted)
    print("Total tracked:", total + deleted if deleted else total)


if __name__ == "__main__":
    main()
