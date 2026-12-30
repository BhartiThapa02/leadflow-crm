"""Finds the company facts that fit a question. This is the "retrieval" in RAG."""

import logging
import re

from celery import shared_task
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from pgvector.django import CosineDistance

from . import gemini
from .models import CompanyFact

logger = logging.getLogger(__name__)


@shared_task
def embed_fact(fact_id):
    """Store the meaning of a fact as numbers, so it can be found by meaning."""
    fact = CompanyFact.objects.filter(pk=fact_id).first()
    if fact is None or not gemini.is_on():
        return
    try:
        vector = gemini.embed(f"{fact.title}\n{fact.content}", "document")
    except gemini.AIUnavailable as error:
        logger.warning("Could not embed fact %s: %s", fact_id, error)
        return
    # Save only if nobody edited the fact in the meantime.
    CompanyFact.objects.filter(pk=fact.pk, updated_at=fact.updated_at).update(embedding=vector)


def find_facts(company, question, limit=4):
    """The best matching facts, always from this company only."""
    facts = CompanyFact.objects.filter(company=company)
    if gemini.is_on() and facts.filter(embedding__isnull=False).exists():
        try:
            vector = gemini.embed(question[:4000], "query")
            return list(
                facts.filter(embedding__isnull=False)
                .annotate(distance=CosineDistance("embedding", vector))
                .order_by("distance")[:limit]
            )
        except gemini.AIUnavailable as error:
            logger.warning("Meaning search failed, using word search: %s", error)
    return find_facts_by_words(facts, question, limit)


def find_facts_by_words(facts, question, limit):
    words = list(dict.fromkeys(re.findall(r"[^\W\d_]{3,}", question.lower())))[:40]
    if not words:
        return []
    query = SearchQuery(words[0], config="english")
    for word in words[1:]:
        query |= SearchQuery(word, config="english")
    vector = SearchVector("title", weight="A", config="english") + SearchVector(
        "content", weight="B", config="english"
    )
    return list(
        facts.annotate(match=vector, rank=SearchRank(vector, query))
        .filter(match=query)
        .order_by("-rank")[:limit]
    )