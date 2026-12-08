import re
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    content: str


_FRONT_MATTER = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)
_MD_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\((?:<[^>]*>|[^)\s]*)(?:\s+\"[^\"]*\")?\)")
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


class TextChunker:
    """Markdown-aware chunker.

    - Removes YAML front matter and link URLs (keeps the link text), which
      otherwise fill chunks with noise (long GitHub URLs in tables).
    - Splits by headings so a section such as "## The six divisions" stays
      together, and prefixes every chunk with "Title > Heading > Sub-heading"
      so each chunk says what it is about (helps BM25, embeddings and the LLM).
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
    ):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")

        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be non-negative and smaller than chunk_size"
            )

        self.chunk_size = chunk_size
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    @staticmethod
    def _clean(text: str) -> str:
        text = text.replace("\r\n", "\n")
        text = _FRONT_MATTER.sub("", text)
        text = _MD_LINK.sub(r"\1", text)
        return text

    @staticmethod
    def _sections(text: str) -> list[tuple[list[str], str]]:
        """Return (heading_path, body) pairs."""
        sections: list[tuple[list[str], str]] = []
        path: list[tuple[int, str]] = []
        body: list[str] = []
        in_code = False

        def flush():
            content = "\n".join(body).strip()
            if content:
                sections.append(([h for _, h in path], content))
            body.clear()

        for line in text.split("\n"):
            if line.lstrip().startswith("```"):
                in_code = not in_code

            match = None if in_code else _HEADING.match(line)

            if match:
                flush()
                level = len(match.group(1))
                path[:] = [(lvl, h) for lvl, h in path if lvl < level]
                path.append((level, match.group(2).strip()))
            else:
                body.append(line)

        flush()
        return sections

    def split(self, text: str, title: str | None = None) -> list[TextChunk]:
        if not text or not text.strip():
            raise ValueError("Cannot split empty text")

        pieces: list[str] = []

        for headings, body in self._sections(self._clean(text)):
            breadcrumb = " > ".join(
                [title] + headings if title else headings
            )
            prefix = f"{breadcrumb}\n\n" if breadcrumb else ""

            for piece in self.splitter.split_text(body):
                if piece.strip():
                    pieces.append(prefix + piece)

        if not pieces:
            pieces = [p for p in self.splitter.split_text(text) if p.strip()]

        return [
            TextChunk(chunk_index=index, content=piece)
            for index, piece in enumerate(pieces)
        ]
