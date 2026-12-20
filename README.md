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
    <img src="./activity-dark.svg" alt="Twelve months of GitHub activity. Four shades of blue show relative activity. Open the complete list of active dates." width="100%">
  </picture>
</a>

<details>
<summary>How it works · Python, GraphQL &amp; GitHub Actions</summary>

Each square represents one day. The four shades of blue follow GitHub’s relative contribution levels across public and private work. The GraphQL query requests only the date and level for each day, so the calendar never receives exact counts or repository names.

The workflow runs twice a day. If a day is missing from the response or previously recorded activity disappears, it keeps the last verified calendar online. Run `python3 -m unittest -v` locally to check the rendering and privacy rules without credentials.

[Source](./activity.py) · [Colour scale and privacy tests](./test_levels.py) · [Calendar tests](./test_year.py) · [Workflow runs](https://github.com/Hverdagsblik/Hverdagsblik/actions/workflows/calendar.yml)

</details>
