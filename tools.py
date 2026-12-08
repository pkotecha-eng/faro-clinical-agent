"""
FARO Clinical Agent - Data Tools
Handles PubMed and ClinicalTrials.gov API calls
"""

import re
import time

import requests
import xmltodict
from typing import Any

PUBMED_RETRY_DELAYS = (1, 2)  # seconds, applied between attempts


def _get_with_retry(url: str, params: dict, expect_content_type: str, timeout: int = 10):
    """GET with validation + retry/backoff for non-200 or wrong-content-type responses.

    NCBI's eutils intermittently return non-200 or non-XML/JSON bodies under
    request load (observed directly: 1-3 failures per 10 calls when fired
    back-to-back or concurrently, 0 failures when called in isolation) even
    though the request itself is well-formed. Retrying with backoff absorbs
    that transient failure instead of surfacing it as a hard error on the
    first hiccup.
    """
    last_detail = None
    for attempt in range(len(PUBMED_RETRY_DELAYS) + 1):
        resp = requests.get(url, params=params, timeout=timeout)
        content_type = resp.headers.get("content-type", "")
        if resp.status_code == 200 and expect_content_type in content_type:
            return resp
        last_detail = (
            f"status={resp.status_code} content-type={content_type!r} "
            f"body[:200]={resp.text[:200]!r}"
        )
        if attempt < len(PUBMED_RETRY_DELAYS):
            time.sleep(PUBMED_RETRY_DELAYS[attempt])
    raise RuntimeError(f"GET {url} failed after {len(PUBMED_RETRY_DELAYS) + 1} attempts: {last_detail}")


def search_pubmed(query: str, max_results: int = 5) -> list[dict]:
    """Search PubMed for peer-reviewed biomedical literature."""
    try:
        # Search for IDs
        search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        search_params = {
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "retmode": "json",
        }
        search_resp = _get_with_retry(search_url, search_params, expect_content_type="json")
        ids = search_resp.json().get("esearchresult", {}).get("idlist", [])

        if not ids:
            return []

        # Fetch details
        fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        fetch_params = {
            "db": "pubmed",
            "id": ",".join(ids),
            "retmode": "xml",
        }
        fetch_resp = _get_with_retry(fetch_url, fetch_params, expect_content_type="xml")
        data = xmltodict.parse(fetch_resp.text)

        articles = data.get("PubmedArticleSet", {}).get("PubmedArticle", [])
        if isinstance(articles, dict):
            articles = [articles]

        results = []
        for article in articles:
            medline = article.get("MedlineCitation", {})
            article_data = medline.get("Article", {})
            abstract = article_data.get("Abstract", {})
            abstract_text = abstract.get("AbstractText", "")
            if isinstance(abstract_text, list):
                abstract_text = " ".join(
                    t if isinstance(t, str) else t.get("#text", "")
                    for t in abstract_text
                )
            elif isinstance(abstract_text, dict):
                abstract_text = abstract_text.get("#text", "")

            authors_list = article_data.get("AuthorList", {}).get("Author", [])
            if isinstance(authors_list, dict):
                authors_list = [authors_list]
            authors = []
            for a in authors_list[:3]:
                last = a.get("LastName", "")
                first = a.get("ForeName", "")
                if last:
                    authors.append(f"{last} {first}".strip())

            pmid = str(medline.get("PMID", {}).get("#text", ""))
            journal = article_data.get("Journal", {})
            journal_title = journal.get("Title", "")
            pub_date = journal.get("JournalIssue", {}).get("PubDate", {})
            year = pub_date.get("Year", pub_date.get("MedlineDate", ""))[:4] if pub_date else ""

            results.append({
                "title": article_data.get("ArticleTitle", "Untitled"),
                "authors": authors,
                "journal": journal_title,
                "year": year,
                "abstract": abstract_text,
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            })

        return results

    except Exception as e:
        return [{"error": str(e)}]


def search_clinical_trials(
    condition: str,
    status: str = "RECRUITING",
    intervention: str = "",
    max_results: int = 5,
) -> list[dict]:
    """Search ClinicalTrials.gov for clinical studies."""
    try:
        url = "https://clinicaltrials.gov/api/v2/studies"
        params = {
            "query.cond": condition,
            "query.intr": intervention,
            "filter.overallStatus": status,
            "pageSize": max_results,
            "format": "json",
        }
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        studies = data.get("studies", [])

        results = []
        for study in studies:
            protocol = study.get("protocolSection", {})
            id_module = protocol.get("identificationModule", {})
            status_module = protocol.get("statusModule", {})
            desc_module = protocol.get("descriptionModule", {})
            conditions_module = protocol.get("conditionsModule", {})
            design_module = protocol.get("designModule", {})
            eligibility_module = protocol.get("eligibilityModule", {})
            contacts_module = protocol.get("contactsLocationsModule", {})
            sponsor_module = protocol.get("sponsorCollaboratorsModule", {})

            outcomes_mod = protocol.get("outcomesModule", {})

            primary_outcomes = outcomes_mod.get("primaryOutcomes") or []
            primary_outcome = primary_outcomes[0].get("measure", "") if primary_outcomes else ""
            if len(primary_outcome) > 300:
              primary_outcome = primary_outcome[:297] + "..."

            secondary_outcomes_list = outcomes_mod.get("secondaryOutcomes") or []
            secondary_outcome_strs = [
              o.get("measure", "") for o in secondary_outcomes_list[:3] if isinstance(o, dict)
            ]
            secondary_outcome = "; ".join(secondary_outcome_strs)
            if len(secondary_outcome) > 300:
              secondary_outcome = secondary_outcome[:297] + "..."

            nct_id = id_module.get("nctId", "")
            phases = design_module.get("phases", [])
            phase = ", ".join(phases) if phases else "N/A"
            locations = contacts_module.get("locations", [])
            location_names = [
                f"{loc.get('city', '')}, {loc.get('country', '')}"
                for loc in locations[:3]
            ]

            criteria_raw = eligibility_module.get("eligibilityCriteria", "")
            if "Exclusion Criteria:" in criteria_raw:
                parts = criteria_raw.split("Exclusion Criteria:")
                inclusion_criteria = parts[0].replace("Inclusion Criteria:", "").strip()[:600]
                exclusion_criteria = parts[1].strip()[:800]
            else:
                inclusion_criteria = criteria_raw[:400]
                exclusion_criteria = ""

            results.append({
                "nct_id": nct_id,
                "title": id_module.get("briefTitle", "Untitled"),
                "status": status_module.get("overallStatus", "N/A"),
                "phase": phase,
                "sponsor": sponsor_module.get("leadSponsor", {}).get("name", "N/A"),
                "conditions": ", ".join(conditions_module.get("conditions", [])),
                "brief_summary": desc_module.get("briefSummary", ""),
                "inclusion_criteria": inclusion_criteria,
                "exclusion_criteria": exclusion_criteria,
                "min_age": eligibility_module.get("minimumAge", "N/A"),
                "max_age": eligibility_module.get("maximumAge", "N/A"),
                "locations": location_names,
                "url": f"https://clinicaltrials.gov/study/{nct_id}",
                "primary_outcome": primary_outcome,
                "secondary_outcomes": secondary_outcome,
            })

        return results

    except Exception as e:
        return [{"error": str(e)}]


ISRCTN_FETCH_LIMIT = 100  # most hits are closed or off-topic, so over-fetch

# Words that qualify a condition without identifying it.
ISRCTN_GENERIC_WORDS = frozenset({
    "a", "an", "and", "the", "of", "in", "for", "with", "or", "to",
    "adult", "adults", "child", "children", "childhood", "pediatric", "paediatric",
    "classic", "disease", "disorder", "syndrome", "type",
})


def _isrctn_query_terms(query: str) -> set[str]:
    """Words that identify the condition. Short names such as "CAH" are kept."""
    words = set(re.findall(r"[a-z0-9]+", query.lower()))
    specific = {w for w in words - ISRCTN_GENERIC_WORDS if len(w) > 1}
    return specific or words


def _isrctn_is_relevant(query: str, text: str) -> bool:
    """True only if every identifying query word appears as a whole word."""
    terms = _isrctn_query_terms(query)
    return bool(terms) and terms <= set(re.findall(r"[a-z0-9]+", text.lower()))


def _isrctn_is_recruiting(status: str | None) -> bool:
    """Exact match: a missing or unrecognized status counts as not recruiting."""
    return (status or "").strip().lower() == "recruiting"


def search_isrctn(query: str, max_results: int = 5) -> list[dict]:
    """Search ISRCTN registry for recruiting UK and European clinical trials."""
    try:
        url = "https://www.isrctn.com/api/query/format/who"
        params = {"q": query, "limit": ISRCTN_FETCH_LIMIT}
        resp = requests.get(url, params=params, timeout=15)
        data = xmltodict.parse(resp.content)

        trials_el = (data.get("trials") or {}).get("trial")
        if not trials_el:
            return []
        if isinstance(trials_el, dict):
            trials_el = [trials_el]

        results = []
        for trial in trials_el:
            main = trial.get("main") or {}
            title = main.get("public_title") or ""
            condition = main.get("hc_freetext") or ""
            criteria = trial.get("criteria") or {}
            # Exclusion criteria are never matched: a mention there means the opposite.
            searchable = " ".join(
                part for part in (
                    title, condition, main.get("scientific_title"), main.get("acronym"),
                    criteria.get("inclusion_criteria"),
                ) if part
            )

            if not _isrctn_is_recruiting(main.get("recruitment_status")):
                continue
            if not _isrctn_is_relevant(query, searchable):
                continue

            countries_el = trial.get("countries") or {}
            country_raw = countries_el.get("country2")
            if isinstance(country_raw, list):
                countries = [c for c in country_raw if c]
            elif country_raw:
                countries = [country_raw]
            else:
                countries = []

            primary_outcome_el = trial.get("primary_outcome") or {}
            primary_outcome = primary_outcome_el.get("prim_outcome") or ""

            results.append({
                "trial_id": main.get("trial_id", ""),
                "title": title,
                "status": main.get("recruitment_status", "N/A"),
                "phase": main.get("phase", "N/A"),
                "sponsor": main.get("primary_sponsor", "N/A"),
                "condition": condition,
                "primary_outcome": primary_outcome[:300] if primary_outcome else "",
                "countries": countries,
                "min_age": criteria.get("agemin", "N/A"),
                "max_age": criteria.get("agemax", "N/A"),
                "gender": criteria.get("gender", "N/A"),
                "inclusion_criteria": (criteria.get("inclusion_criteria") or "")[:600],
                "exclusion_criteria": (criteria.get("exclusion_criteria") or "")[:800],
                "url": main.get("url", ""),
            })

            if len(results) >= max_results:
                break

        return results

    except Exception as e:
        return [{"error": str(e)}]