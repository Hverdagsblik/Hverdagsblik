<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./banner-light.svg">
  <img src="./banner-dark.svg" alt="Hverdagsblik · Software and Law" width="100%">
</picture>

<p align="center">
  Interested in how law shapes public decisions, protects individual rights and governs the use of technology.
</p>

<a href="./active-days.txt">
  <picture>
    <source media="(max-width: 760px) and (prefers-color-scheme: light)" srcset="./activity-mobile-light.svg">
    <source media="(max-width: 760px)" srcset="./activity-mobile-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./activity-light.svg">
    <img src="./activity-dark.svg" alt="Twelve months of GitHub activity. One gold square per active day. Open the complete list of active dates." width="100%">
  </picture>
</a>

<details>
<summary>How this calendar protects privacy</summary>

A Python script reads GitHub’s contribution calendar twice a day. It keeps only the dates with activity. One contribution and a hundred on the same day produce identical images. If GitHub returns an incomplete calendar, the previous version stays online.

[Python source](./activity.py) · [Privacy tests](./test_activity.py) · [Calendar tests](./test_year.py) · [Workflow runs](https://github.com/Hverdagsblik/Hverdagsblik/actions/workflows/calendar.yml)

</details>
