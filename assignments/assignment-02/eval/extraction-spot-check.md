# Extraction Spot-Check

Date: 2026-12-11

I manually checked two saved postings against the original PDF text extracted with this project's PDF/OCR utility.

## Posting identifiers

1. `indeed1.pdf` / `indeed1.json`
2. `indeed3.pdf` / `indeed3.json`

## Field comparison

| Schema field | `indeed1.pdf` / `indeed1.json` | `indeed3.pdf` / `indeed3.json` |
|---|---|---|
| Job title | **Correct**. Both identify `PL/SQL Developer`. | **Correct**. Both identify `Senior Software Engineer`. |
| Company | **Correct**. `CMiC` is captured. | **Correct**. `Soneil Spark` is captured. |
| Location | **Correct**. Toronto, ON matches the PDF. | **Correct**. Brampton, ON L6T 3T6 matches the PDF. |
| Remote status | **Correct**. The PDF says hybrid and the JSON says `hybrid`. | **Correct**. The PDF says permanent/full-time with on-site parking and the JSON says `onsite`. |
| Required skills | **Correct**. The JSON includes Oracle/PLSQL, SQL, tuning, Java, REST APIs, Agile, and the major technical requirements. | **Correct**. The JSON includes backend/APIs, relational and NoSQL databases, AWS/cloud, Docker, CI/CD, AI coding platforms, and frontend exposure. |
| Preferred skills | **Correct**. Frameworks, tools, CI/CD, API lifecycle, and security practices match the "Nice to Have" section. | **Correct** with no material discrepancy. It captures Go, IoT, EV protocols, internal tooling, and infrastructure-adjacent work. |
| Experience level | **Correct**. It summarizes the posting's stated `3-7+ years` requirement as Intermediate to Senior. | **Correct**. It captures the stated `7+ years` senior requirement. |
| Education requirements | **Correct** / missing in source. The PDF states no degree requirement, so an empty list is appropriate. | **Correct** / missing in source. The PDF states no degree requirement, so an empty list is appropriate. |
| Salary range | **Correct**. The PDF lists $70,000-$115,000 per year. Currency was left null because the PDF itself does not write `CAD` in the salary line. | **Incorrect then corrected**. The PDF lists $105,000-$125,000 per year, but the original JSON inferred `"CAD"` even though no currency code is stated in the salary line. |
| Key responsibilities | **Correct**. Database work, REST APIs, integration, troubleshooting, translation of requirements, and Agile match the PDF. | **Correct**. Backend/API delivery, data-layer ownership, scaling, frontend collaboration, deployment/CI/CD, documentation, and technical leadership match the PDF. |
| Interview signals - explicit process | **Correct**. The JSON records the recruitment/accommodation and AI-assistance process statements. | **Correct** / no process stated. The PDF contains no explicit interview-process statement, so the list is empty. |
| Interview signals - technical assessments | **Correct** / not stated. The JSON is empty and the PDF does not name a technical assessment. | **Correct** / not stated. The JSON is empty and the PDF does not name a technical assessment. |
| Interview signals - competency/values language | **Correct**. The JSON captures problem-solving, ownership, learning, collaboration, adaptability, quality, and data-driven language. | **Correct**. It captures high ownership, independence, architectural judgment, mentorship, cross-stack flexibility, and technical-leadership language. |

## Change and re-check

In my first run the model actually wasn't able to read much information and only had 3-4 fields filled out with everything else being null. At first I thought the issue could be that indeed doesn't post much information but after manually rechecking I realized that it wasn't able to see it as text so I used rapidocr-onnxruntime in order to properly extract the information from the PDFS. 