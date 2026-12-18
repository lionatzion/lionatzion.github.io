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
- The repository uses branch-based Pages. The workflow compares the deployed JavaScript with the validated snapshot first. It waits for active Pages builds and requests one recovery build only after a minute of mismatches on an unchanged branch with no pending build. A successful build of that commit also gets ten minutes to reach the cache. A failed network read alone never requests a build. A final byte comparison is mandatory. Temporary HTTP failures on public sources get up to two retries, with a shared 90-second budget for backoff and extra request timeouts. Long provider delays defer to the next scheduled run. All changes use the GitHub job token. No personal tokens or Mac services are needed.

## Maintenance

See the run summary and annotations for errors. Review exact source dates before retrying, particularly after a stock split. Every new baseline is versioned so existing scenario links continue to work. Keep historical links reproducible. Review the holiday calendar if NYSE rules change. GitHub can delay scheduled jobs and disables scheduled workflows after 60 days of inactivity in public repositories.


## Portfolio reconciliation

The job selects the latest amendment for each date and pairs the SEC N-PORT with a matching N-CSR or N-CSRS. It checks the issuer, report period, total investments against positive investment lines, asset and liability arithmetic, rounded statement totals, exact outstanding shares and per-share NAV. Incomplete periods remain pending. A new official NAV can be displayed without changing the modeled portfolio. A quarterly holdings schedule with no exact share count is insufficient.

Each reconciled version stores the paired filing links, share count, exact net assets, modeled exposures and valuation references. The calculator uses the full reported net assets once. All unmodeled positions remain inside that amount. The OpenAI weight, where disclosed in the supported format, replaces the vehicle balance and is capped at that balance. Without the weight the exposure is held flat. New vehicles require a verified mapping before they contribute an incremental gain. Missing recognized holdings get no uplift.

For later periods, two historical prices must agree on each relevant public holding's last trading close on or before the report date. Private references absorb dated assumptions and qualifying financing observations through the cutoff. Only later changes enter the default scenario. The December 2026 expanded illustration is retired at the next rollover. Per-company inputs are proxies and cannot establish the exact economic marks inside private investment vehicles.

Run `python3 -m unittest discover -s .github/vcx` for reconciliation tests. The browser check also verifies the current baseline, current default and a historical scenario.

## November 2026 interim estimate

The [December 15 prospectus supplement](https://www.sec.gov/Archives/edgar/data/1867090/000121390026129744/ea0315502-01_424b3.htm) gives a November 30 NAV of $26.34. The monthly NAV parser recognizes this wording. Review warnings for any unparsed or conflicting dated NAV. Later confirmed NAVs can update the reported card independently.

The reviewed November supplement supplies rounded holdings and sales of 226,435 shares since September. The estimated denominator is 36,247,380 + 226,435, assuming no other share changes. Multiplying by the rounded NAV gives estimated net assets. The gross investment schedule totals $1,120,503,000. The OpenAI weight uses gross investments. The displayed issuer weights sum to 99.8% due to rounding. The model counts neither the issue proceeds nor the pre-November-end appreciation a second time.

Run `python3 .github/vcx/interim.py /path/to/ea0315502-01_424b3.htm` with the original filing to check the reviewed inputs. This version is specific to that supplement. New supplements need independent evidence for the denominator. The normal daily flow can supersede the interim version with a matched exact report of the same or a later date. Earlier shared links retain their stored assumptions.

## Share issuance and completed repurchases

The closing workflow reads recent Fundrise SEC HTML reports, prospectuses and 8-K filings, including linked HTML exhibits 99 in the same accession. The scan checks up to 20 primary documents and three exhibits per 8-K. It uses the existing SEC contact and schedules. The transaction history starts October 1, 2026. The September balance sheet already incorporates prior activity.

Each refresh rebuilds shares and cash from the holdings date and the dated disclosure history. A newer NAV alone does not move this cutoff. Issuances add shares and proceeds. Repurchases remove shares and cost. Net proceeds and stated costs take priority over gross proceeds and average prices. Rounded amounts, gross proceeds and price-based cash estimates can differ from actual net cash. Dates are inclusive. A later matched balance sheet absorbs all trades through its date. The calculator never reapplies the November sale to the November estimate.

Repeated periods count once. A consistent longer total covers its component periods. Amended totals for the same period replace the original. A period spanning the holdings date needs an exact comparable prefix through that date. Ambiguity, incomplete downloads and conflicting inputs trigger a warning and retry. The site keeps the last verified activity for that portfolio or the new baseline alone if the portfolio changed. Check the workflow summary and source filing when review is pending. Unsupported formats such as images, tables without accompanying text and some other wording can escape detection. A clean scan cannot prove no trades occurred.

Shared links include the portfolio version and the share activity version. Links predating this change retain their original assumptions. A hypothetical purchase comes last, defaults to zero and uses whole shares. The illustrative cap uses 10% of estimated November shares less disclosed repurchases in periods overlapping the program, including purchases since absorbed by a balance sheet. It is an estimate of capacity. The board authorization alone has zero effect on NAV.

Run `python3 -m unittest discover -s .github/vcx` and `python3 .github/vcx/check.py` with Chrome available as `google-chrome` or via `CHROME_BIN`. The browser check includes synthetic trades that never enter published data.

## Independent Cloudflare backup

The `vcx-close-backup` Worker uses one SQLite-backed Durable Object named `vcx`. Its alarm checks GitHub Pages at 6:12 p.m., 7:42 p.m., 10:42 p.m. and 6:42 a.m. the following day, Eastern time. It schedules the next wakeup before external requests. No cron slot or public HTTP route is required for normal operation.

A matching session and completion date skip dispatch. Missing, unreadable or stale public data triggers the existing Recovery workflow on main. GitHub repeats its own checks before publication. The Worker never runs downloaded JavaScript or writes calculator inputs. The one-time installation probe deliberately dispatches even when current. Cloudflare logs record the action, target and next alarm.

The private GitHub App installation is limited to this repository with Actions write and metadata read permissions. The signing key lives in the encrypted Worker secret `GH_APP`. Each dispatch requests a short-lived token limited to this repository. The SEC contact stays in GitHub Actions.

Run `node --test .github/vcx/backup/test.mjs` to check the calendar, date gates and GitHub requests. From the backup folder, deploy with `npx wrangler deploy` to the existing Worker. Preserve its namespace, name and binding so the stored alarm survives updates. Only a fresh installation needs the temporary authenticated bootstrap entry point, a unique setup secret and an initial POST. Disable the route and remove the setup secret after verifying the alarm.

The timer depends on Cloudflare availability and the account's shared Free quotas. Recovery still requires GitHub Actions, Pages and usable market data. Review the exchange calendar when NYSE rules change.

For a direct health check, use an account-internal Durable Object binding to class `CloseClock` in script `vcx-close-backup`. Call `env.CLOCK.getByName('vcx').inspectClock()` for the next UTC alarm time and the last regular and test results. The production Worker exposes no HTTP handler.
