# Marketing-Audit-AI

  What Was Built

  17 Skills (all registered and active — visible in the list above):

  ┌───────────────────────────┬─────────────┬──────────────────────┐
  │          Command          │    Cost     │        Output        │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market set-client "Name" │ Free        │ Sets active client   │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market quick <url>       │ ~$0.001     │ QUICK-SNAPSHOT.md    │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market seo <url>         │ ~$0.015     │ SEO-AUDIT.md         │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market keywords <topic>  │ ~$0.005     │ KEYWORD-RESEARCH.md  │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market competitors <url> │ ~$0.015     │ COMPETITOR-REPORT.md │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market copy <url>        │ ~$0.008     │ COPY-SUGGESTIONS.md  │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market emails <topic>    │ ~$0.010     │ EMAIL-SEQUENCES.md   │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market social <topic>    │ ~$0.010     │ SOCIAL-CALENDAR.md   │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market ads <url>         │ ~$0.012     │ AD-CAMPAIGNS.md      │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market funnel <url>      │ ~$0.015     │ FUNNEL-ANALYSIS.md   │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market landing <url>     │ ~$0.015     │ LANDING-CRO.md       │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market launch <product>  │ ~$0.012     │ LAUNCH-PLAYBOOK.md   │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market proposal <client> │ ~$0.012     │ CLIENT-PROPOSAL.md   │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market report <url>      │ ~$0.020     │ MARKETING-REPORT.md  │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market report-pdf <url>  │ ~$0.025     │ MARKETING-REPORT.pdf │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market brand <url>       │ ~$0.008     │ BRAND-VOICE.md       │
  ├───────────────────────────┼─────────────┼──────────────────────┤
  │ /market audit <url>       │ ~$0.05-0.08 │ MARKETING-AUDIT.md   │
  └───────────────────────────┴─────────────┴──────────────────────┘

  5 Parallel Agents for the full audit (each receives compact JSON, not raw HTML)

  9 Python Scripts that do all data collection for free (local compute)

  ---
  Next Steps

  1. Install dependencies:
  cd ~/Desktop/Web\ Scripts/Marketing-Tools-AI && bash setup.sh
  2. Add DataForSEO credentials (for keyword volumes) to config/.env — free trial at dataforseo.com
  3. Set your first client and run a test:
  /market set-client "Test Client"
  /market quick https://yoursite.com

  Reports auto-save to ~/clients/Test Client/2026-03-09/
