"""Shared test fixtures: tiny Excel and PDF files built on the fly (no real data, no network)."""

import openpyxl
import pymupdf
import pytest


@pytest.fixture
def sample_workbook(tmp_path):
    """A small workbook shaped like the real ones: merged title in row 1, header in row 2,
    formula cells (which have no stored value, like the real files) and a TOTAL row."""
    workbook = openpyxl.Workbook()

    sheet = workbook.active
    sheet.title = "Headcount by Department"
    sheet.append(["Test Report 2024"])
    sheet.merge_cells("A1:G1")
    sheet.append(
        [
            "Department",
            "Total Employees",
            "Active",
            "Terminated",
            "Attrition %",
            "Avg Salary (EUR)",
            "Dept Budget (EUR)",
        ]
    )
    sheet.append(["Engineering", 18, 17, 1, "=D3/B3", None, 850000])
    sheet.append(["HR", 7, 6, 1, "=D4/B4", None, 210000])
    sheet.append(
        ["TOTAL", "=SUM(B3:B4)", "=SUM(C3:C4)", "=SUM(D3:D4)", "=D5/B5", "=AVERAGE(F3:F4)", 0]
    )

    sheet = workbook.create_sheet("Score Distribution")
    sheet.append(["Scores FY2024"])
    sheet.merge_cells("A1:E1")
    sheet.append(["Rating Label", "Score Range", "Count", "% of Total", "vs FY2023"])
    sheet.append(["Outstanding", "4.5 \u2013 5.0", 9, "=C3/SUM($C$3:$C$4)", "+2"])
    sheet.append(["Needs Improvement", "1.0 \u2013 2.0", 2, "=C4/SUM($C$3:$C$4)", "-4"])
    sheet.append(["TOTAL", None, "=SUM(C3:C4)", "=SUM(D3:D4)", None])

    path = tmp_path / "sample.xlsx"
    workbook.save(path)
    return path


@pytest.fixture
def sample_pdf(tmp_path):
    """A 2-page PDF with a literal '(cid:127)' bullet, like the real PDFs pdfplumber reads."""
    document = pymupdf.open()
    first = document.new_page()
    first.insert_text((72, 72), "Sample Policy")
    first.insert_text((72, 100), "(cid:127) First bullet")
    second = document.new_page()
    second.insert_text((72, 72), "Second page text")
    path = tmp_path / "sample.pdf"
    document.save(str(path))
    document.close()
    return path


# ---------------------------------------------------------------- fakes for the OpenAI client
# They replace the network so unit tests are fast, free and deterministic.

from types import SimpleNamespace


class FakeOpenAI:
    """Mimics the parts of the `openai` client that we use: embeddings and chat completions.

    `embed(text)` decides the vector of a text; `reply` is what the chat model "says".
    `calls` records every request so a test can check what was (not) sent.
    """

    def __init__(self, embed=None, reply="Answer [1]."):
        self.embed = embed or (lambda text: [float(len(text) % 7 + 1), 1.0, 0.0])
        self.reply = reply
        self.calls = {"embeddings": [], "chat": []}
        self.embeddings = SimpleNamespace(create=self._embeddings_create)
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._chat_create))

    def _embeddings_create(self, model, input):
        self.calls["embeddings"].append(list(input))
        # Return items in REVERSED order on purpose: the code must use `index`, not the order.
        data = [SimpleNamespace(index=i, embedding=self.embed(t)) for i, t in enumerate(input)]
        return SimpleNamespace(data=data[::-1], usage=SimpleNamespace(total_tokens=len(input) * 10))

    def _chat_create(self, model, messages, **kwargs):
        self.calls["chat"].append(messages)
        message = SimpleNamespace(content=self.reply)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=message)],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20),
        )


@pytest.fixture
def fake_openai():
    return FakeOpenAI()


def make_chunk(file="01_employee_handbook.pdf", section="3. Leave Policy", text="25 days", **extra):
    """A retrieved chunk as the vector store returns it."""
    metadata = {
        "file_name": file,
        "doc_type": "excel" if file.endswith(".xlsx") else "pdf",
        "category": "onboarding_people_ops",
        "title": "Employee Handbook",
        "section": section,
        "page_start": 1,
        "page_end": 1,
        "row_start": 3,
        "sensitive": False,
    }
    metadata.update(extra)
    return {"id": f"{file}-{section}", "content": text, "metadata": metadata, "score": 0.8}


class FakeStore:
    """Stands in for VectorStore: returns canned chunks and remembers how it was called."""

    def __init__(self, chunks=None, healthy=True):
        self.chunks = chunks if chunks is not None else [make_chunk()]
        self.healthy = healthy
        self.searches = []

    def search(self, query_vector, k=5, category=None, include_sensitive=False, exact=False):
        self.searches.append({"k": k, "category": category, "include_sensitive": include_sensitive})
        visible = [c for c in self.chunks if include_sensitive or not c["metadata"]["sensitive"]]
        return visible[:k]

    def list_documents(self, include_sensitive=False):
        return [{"file_name": c["metadata"]["file_name"]} for c in self.chunks]

    def ping(self):
        return self.healthy
