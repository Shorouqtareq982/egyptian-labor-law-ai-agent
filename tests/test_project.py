"""Offline tests: fake LLM and fake embeddings, so no API key or model download is needed.

    pytest -q
The article texts below are invented placeholders, NOT the real law.
"""
import json

import pytest

from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models import FakeListChatModel

from chains.keyword_search import BM25
from chains.retrieval_chain import _with_neighbors
from config import settings
from graph.workflow import build_graph
from ingestion.document_loader import load_pdf
from ingestion.text_cleaner import clean_pages, clean_text
from ingestion.text_splitter import split_law
from ingestion.vector_store import build_store

PAGES = [
    Document(page_content="( المادة الأولى )\nنص إصدار تجريبي.\n( المادة الثانية )\nنص إصدار تجريبي.\n"
                          "( المادة الثالثة )\nنص تجريبي."),
    Document(page_content="الباب الأول\nمادة (1):\nتعريفات تجريبية تشير إلى\nالمادة 9 من هذا النص.\n"
                          "مادة (2):\n" + "نص تجريبي طويل عن إنهاء العقد. " * 80),
]


def j(**data):
    return json.dumps(data, ensure_ascii=False)


ANALYSIS = j(in_scope=True, user_role="عامل", case_type="فصل", facts=["فصل بدون إنذار"],
             incident_date="2026-03", critical_missing=[], other_missing=["نوع العقد"])
QUERIES = j(queries=["إنهاء عقد العمل"])
REVIEW_OK = j(passed=True, issues=[])


def draft(article_id):
    arg = {"point": "حجة تجريبية", "article_ids": [article_id]}
    return j(applied_articles=[{"article_id": article_id, "relevance": "صلة"}],
             employee_arguments=[arg], employer_arguments=[arg],
             legal_analysis="تحليل", simple_explanation="خلاصة", limitations=[])


def make_graph(tmp_path, analysis=ANALYSIS, drafts=("L-2",)):
    store = build_store(split_law(PAGES), DeterministicFakeEmbedding(size=32), tmp_path)
    llms = {
        "analyzer": FakeListChatModel(responses=[analysis]),
        "researcher": FakeListChatModel(responses=[QUERIES]),
        "reasoner": FakeListChatModel(responses=[draft(d) for d in drafts]),
        "reviewer": FakeListChatModel(responses=[REVIEW_OK]),
    }
    return build_graph(llms, store)


def test_cleaner_keeps_numbers():
    assert clean_text("مـــادة  (١٢):\u200f\n\n\n\n- 5 -\nنَصّ") == "مادة (12):\n\nنص"


def test_splitter_separates_numberings_and_ignores_references():
    ids = list(dict.fromkeys(c.metadata["article_id"] for c in split_law(PAGES)))
    assert ids == ["I-1", "I-2", "I-3", "L-1", "L-2"]


def test_full_run(tmp_path):
    result = make_graph(tmp_path).invoke({"user_query": "اتفصلت"})
    report = result["final_report"]
    assert report.review_passed
    article = report.relevant_articles[0]
    assert article.article_id == "L-2" and article.page == 2
    assert article.text.count("نص تجريبي طويل") == 80  # chunks re-joined without repeats


def test_invented_citation_triggers_one_retry(tmp_path):
    result = make_graph(tmp_path, drafts=("L-99", "L-2")).invoke({"user_query": "اتفصلت"})
    assert result["retries"] == 1 and result["final_report"].review_passed


def test_invented_citation_is_removed_after_retry(tmp_path):
    report = make_graph(tmp_path, drafts=("L-99", "L-99")).invoke({"user_query": "x"})["final_report"]
    assert not report.review_passed and report.relevant_articles == [] and report.employee_arguments == []


def test_missing_information_stops_early(tmp_path):
    analysis = j(in_scope=True, critical_missing=["حصل إيه بالظبط؟"])
    result = make_graph(tmp_path, analysis=analysis).invoke({"user_query": "عندي مشكلة"})
    assert result["missing_info"] and "final_report" not in result


def test_clarification_answers_do_not_repeat_missing_questions(tmp_path):
    analysis = j(in_scope=True, critical_missing=["ما هو السبب؟"])
    result = make_graph(tmp_path, analysis=analysis).invoke({
        "user_query": "عندي مشكلة\nإجابات المستخدم:\nما هو السبب؟: معرفش",
        "clarification_rounds": 1,
    })
    assert not result["missing_info"] and "final_report" in result


def test_out_of_scope(tmp_path):
    result = make_graph(tmp_path, analysis=j(in_scope=False)).invoke({"user_query": "وصفة كشري"})
    assert "خارج نطاق" in result["message"]


@pytest.mark.skipif(not settings.PDF_PATH.exists(), reason="law PDF not in data/")
def test_real_pdf_extraction():
    chunks = split_law(clean_pages(load_pdf(settings.PDF_PATH)))
    articles = {c.metadata["article_id"]: c.metadata["full_text"]
                for c in chunks if c.metadata["chunk_index"] == 0}
    assert {a for a in articles if a.startswith("L-")} == {f"L-{n}" for n in range(1, 299)}
    assert {a for a in articles if a.startswith("I-")} == {f"I-{n}" for n in range(1, 14)}
    assert "365" in articles["L-2"]                      # digits not reversed
    assert "الجريدة الرسمية" in articles["I-13"]          # not mistaken for the page header


def test_neighbor_articles_are_added(tmp_path):
    pages = [Document(page_content="".join(f"مادة ({n}):\nنص {n}.\n" for n in range(1, 6)))]
    store = build_store(split_law(pages), DeterministicFakeEmbedding(size=32), tmp_path)
    assert _with_neighbors(store, ["L-3"]) == ["L-3", "L-2", "L-4"]


def test_argument_without_article_is_dropped_not_rejected(tmp_path):
    data = json.loads(draft("L-2"))
    data["employee_arguments"].append({"point": "بلا سند", "article_ids": []})
    store = build_store(split_law(PAGES), DeterministicFakeEmbedding(size=32), tmp_path)
    llms = {"analyzer": FakeListChatModel(responses=[ANALYSIS]),
            "researcher": FakeListChatModel(responses=[QUERIES]),
            "reasoner": FakeListChatModel(responses=[json.dumps(data, ensure_ascii=False)]),
            "reviewer": FakeListChatModel(responses=[REVIEW_OK])}
    report = build_graph(llms, store).invoke({"user_query": "x"})["final_report"]
    assert report.review_passed and len(report.employee_arguments) == 1


@pytest.mark.skipif(not settings.PDF_PATH.exists(), reason="law PDF not in data/")
def test_keyword_search_finds_the_termination_rules():
    index = BM25(split_law(clean_pages(load_pdf(settings.PDF_PATH))))
    found = {d.metadata["article_id"] for d in index.search("إنهاء عقد العمل غير محدد المدة بدون إخطار", 6)}
    assert {"L-156", "L-157", "L-164"} <= found
