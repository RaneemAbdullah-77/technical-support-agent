import csv
import json
from bs4 import BeautifulSoup
from dataclasses import dataclass
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader


@dataclass(frozen=True)
class LoadedDocument:
    title: str
    file_name: str
    file_type: str
    source_path: str
    content: str


class DocumentLoader:

    SUPPORTED_EXTENSIONS = {
        ".pdf",
        ".docx",
        ".md",
        ".txt",
        ".json",
        ".csv",
        ".html",
    }

    def load(self, file_path: str | Path) -> LoadedDocument:
        path = Path(file_path).resolve()

        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        extension = path.suffix.lower()

        if extension not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {extension}")

        loaders = {
            ".pdf": self._load_pdf,
            ".docx": self._load_docx,
            ".md": self._load_text,
            ".txt": self._load_text,
            ".json": self._load_json,
            ".csv": self._load_csv,
            ".html": self._load_html,
        }

        content = loaders[extension](path).strip()

        if not content:
            raise ValueError(f"No extractable text found in: {path.name}")

        return LoadedDocument(
            title=path.stem,
            file_name=path.name,
            file_type=extension.lstrip("."),
            source_path=str(path),
            content=content,
        )

    @staticmethod
    def _load_pdf(path: Path) -> str:
        reader = PdfReader(str(path))

        pages = []

        for page in reader.pages:
            text = page.extract_text() or ""

            if text.strip():
                pages.append(text)

        return "\n\n".join(pages)

    @staticmethod
    def _load_docx(path: Path) -> str:
        document = DocxDocument(str(path))

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        return "\n".join(paragraphs)

    @staticmethod
    def _load_text(path: Path) -> str:
        return path.read_text(encoding="utf-8-sig")

    @staticmethod
    def _load_json(path: Path) -> str:
        with path.open("r", encoding="utf-8-sig") as file:
            data = json.load(file)

        return json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        )

    @staticmethod
    def _load_csv(path: Path) -> str:
        with path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            rows = list(csv.reader(file))

        if not rows:
            return ""

        return "\n".join(" | ".join(cell.strip() for cell in row) for row in rows)

    @staticmethod
    def _load_html(path: Path) -> str:
        html = path.read_text(encoding="utf-8-sig")
        soup = BeautifulSoup(html, "html.parser")

        # Remove non-content elements
        for element in soup.select(
            "script, style, svg, noscript, template, iframe, canvas"
        ):
            element.decompose()

        # Extract page title and metadata
        parts = []

        if soup.title and soup.title.get_text(strip=True):
            parts.append(f"Title: {soup.title.get_text(strip=True)}")

        description = soup.find("meta", attrs={"name": "description"})
        if description and description.get("content"):
            parts.append(f"Description: {description['content']}")

        # Prefer meaningful content containers
        main_content = soup.find("main") or soup.find("article")

        text = ""

        if main_content:
            text = main_content.get_text(separator="\n", strip=True)

        if len(text) < 100:
            text = (
                soup.body.get_text(separator="\n", strip=True)
                if soup.body
                else soup.get_text(separator="\n", strip=True)
            )

        if len(text.strip()) < 50:
            raise ValueError("HTML page contains insufficient extractable text.")

        if text:
            parts.append(text)

        return "\n\n".join(parts)
