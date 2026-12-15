# VCX daily close

GitHub-hosted Ubuntu runners check the calculator after each trading session. The Mac can remain off.

| Workflow | When | Purpose |
| --- | --- | --- |
| [Daily close](https://github.com/lionatzion/lionatzion.github.io/actions/workflows/vcx.yml) | 5:37 p.m. and 8:17 p.m. Eastern, Monday through Friday | Refresh and retry |
| [Recovery](https://github.com/lionatzion/lionatzion.github.io/actions/workflows/vcx-recovery.yml) | 02:41 and 12:23 UTC, Tuesday through Saturday | Separate late evening and next morning checks |

Recovery runs at 9:41 p.m. and 7:23 a.m. Eastern in winter, one hour later during daylight saving time. Both workflows depend on GitHub Actions. GitHub can delay or drop an event. The recovery schedule runs even when the primary workflow has no run record.

Every automatic start reads the latest main branch inside the same publication lock. Before 5 p.m. Eastern the target is yesterday, including Friday on Saturday morning. Standard NYSE holidays and weekends are skipped. Short sessions use the same buffer. On an exceptional closure, missing dated prices prevent replacement.

If either the price session or the completion marker is missing for the target day, the job repeats the data checks. Otherwise it checks the public JavaScript against the committed file and requests a Pages rebuild if the site is stale. An incomplete scan clears the completion marker and fails visibly after publishing validated fields. Each run summary records the clock, target, decision and prior state.

For diagnostics, **Run workflow** on **main** in Recovery follows the automatic path. Daily close's manual trigger forces a fresh scan of the latest completed trading session, including on holidays.

## What the checks mean

- All three tickers need two matching dated USD closes. The run summary records prices by provider. A missing consensus, detected split or unusually large move holds back the entire price set.
- New Fundrise NAV figures need an unambiguous official per-share disclosure. The fund NAV is separate from the holdings baseline. The portfolio reconciliation below runs after every source scan.
- The workflow checks EDGAR submissions, SEC structured facts, the fund website and financial news. A secondary index can identify filings when SEC access is limited. The filing search date records a scan, not validation of every document. Review the workflow summary for source gaps.
- Issuer indexes feed dated primary financing disclosures to the calculator. Eligible releases for Ramp, Databricks, Anduril and OpenAI change the closing scenario if newer than the applicable starting assumption. The release date and link appear alongside each figure. Flock and Shield remain informational given their different input structures. News search results never enter the calculation. A missing or ambiguous release retains the last accepted valuation. Verify share classes, pricing basis and potential overlap before interpreting a modeled change as a fund gain.
- The SEC request step alone receives the repository secret `SEC_CONTACT_EMAIL`. It uses a declared contact, refuses redirects and stores only public responses in the temporary runner directory. Rotate the secret through repository settings. The SEC requests run before any external PDF parsing.
- The PDF check uses the annual and semiannual Fundrise document links. The cover date, fund name and per-share NAV must match the period and reconcile to net assets divided by shares. Interim disclosures may appear in dated issuer notices and SEC filing text. New NAVs update the reported card. A change to the underlying portfolio basis requires a separate reconciliation.
- Prior prices, review dates and the official NAV can differ. Each successful check updates its own field. Failed checks keep the corresponding previous values. The workflow checks the rendered calculator against independently calculated results before publishing.
- The repository uses branch-based Pages. The workflow requests a Pages build after writing a validated snapshot and compares the deployed JavaScript with the candidate. All changes use the GitHub job token. No personal tokens or Mac services are needed.

## Maintenance

See the run summary and annotations for errors. Review exact source dates before retrying, particularly after a stock split. Every new baseline is versioned so existing scenario links continue to work. Keep historical links reproducible. Review the holiday calendar if NYSE rules change. GitHub can delay scheduled jobs and disables scheduled workflows after 60 days of inactivity in public repositories.


## Portfolio reconciliation

The job selects the latest amendment for each date and pairs the SEC N-PORT with a matching N-CSR or N-CSRS. It checks the issuer, report period, total investments against positive investment lines, asset and liability arithmetic, rounded statement totals, exact outstanding shares and per-share NAV. Incomplete periods remain pending. A new official NAV can be displayed without changing the modeled portfolio. A quarterly holdings schedule with no exact share count is insufficient.

Each version stores the paired filing links, share count, exact net assets, modeled exposures and valuation references. The calculator uses the full reported net assets once. All unmodeled positions remain inside that amount. The OpenAI weight, where disclosed in the supported format, replaces the vehicle balance and is capped at that balance. Without the weight the exposure is held flat. New vehicles require a verified mapping before they contribute an incremental gain. Missing recognized holdings get no uplift.

For later periods, two historical prices must agree on each relevant public holding's last trading close on or before the report date. Private references absorb dated assumptions and qualifying financing observations through the cutoff. Only later changes enter the default scenario. The December 2026 expanded illustration is retired at the next rollover. Per-company inputs are proxies and cannot establish the exact economic marks inside private investment vehicles.

Run `python3 -m unittest discover -s .github/vcx` for reconciliation tests. The browser check also verifies the current baseline, current default and a historical scenario.
