# VCX daily close

The [workflow](https://github.com/lionatzion/lionatzion.github.io/actions/workflows/vcx.yml) runs on a GitHub-hosted Ubuntu runner at 5:37 p.m. New York time every weekday. The schedule follows daylight saving time. The Python calendar skips standard NYSE holidays. Short sessions use the same evening check. On an exceptional closure, missing dated prices prevent replacement.

Use **Run workflow** on **main** to retry after a delay. Before 5 p.m. ET, a manual run checks the prior completed trading day. A manual run on a weekend or holiday checks the latest completed session. Repeated runs with identical results leave the site unchanged.

## What the checks mean

- All three tickers need two matching dated USD closes. The run summary records prices by provider. A missing consensus, detected split or unusually large move holds back the entire price set.
- New Fundrise NAV figures need an unambiguous official per-share disclosure. The fund NAV is separate from the holdings baseline. A new N-PORT or shareholder report requires reconciliation of the holdings, vehicle mappings, assets and shares before changing that baseline.
- The workflow checks EDGAR submissions, SEC structured facts, the fund website and financial news. A secondary index can identify filings when SEC access is limited. The filing search date records a scan, not validation of every document. Review the workflow summary for source gaps.
- Issuer indexes feed dated primary financing disclosures to the calculator. Eligible releases for Ramp, Databricks, Anduril and OpenAI change the closing scenario if newer than the applicable starting assumption. The release date and link appear alongside each figure. Flock and Shield remain informational given their different input structures. News search results never enter the calculation. A missing or ambiguous release retains the last accepted valuation. Verify share classes, pricing basis and potential overlap before interpreting a modeled change as a fund gain.
- The SEC request step alone receives the repository secret `SEC_CONTACT_EMAIL`. It uses a declared contact, refuses redirects and stores only public responses in the temporary runner directory. Rotate the secret through repository settings. The SEC requests run before any external PDF parsing.
- The PDF check uses the annual and semiannual Fundrise document links. The cover date, fund name and per-share NAV must match the period and reconcile to net assets divided by shares. Interim disclosures may appear in dated issuer notices and SEC filing text. New NAVs update the reported card. A change to the underlying portfolio basis requires a separate reconciliation.
- Prior prices, review dates and the official NAV can differ. Each successful check updates its own field. Failed checks keep the corresponding previous values. The workflow checks the rendered calculator against independently calculated results before publishing.
- The repository uses branch-based Pages. The workflow requests a Pages build after writing a validated snapshot and compares the deployed JavaScript with the candidate. All changes use the GitHub job token. No personal tokens or Mac services are needed.

## Maintenance

See the run summary and annotations for errors. Review exact source dates before retrying, particularly after a stock split. A new portfolio baseline needs updated tests and versioned scenario links. Keep historical links reproducible. Review the holiday calendar if NYSE rules change. GitHub can delay scheduled jobs and disables scheduled workflows after 60 days of inactivity in public repositories.
