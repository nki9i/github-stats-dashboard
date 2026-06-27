# 📈 GitHub Stats Dashboard

A beautiful, self-hosted dashboard for your GitHub activity — contributions, streaks, top languages, repo stats, and more.

## Features

- 🔥 **Contribution heatmap** — full year calendar view
- 🏆 **Streak tracker** — current and longest streaks
- 🌐 **Language breakdown** — across all your repos
- ⭐ **Top repos** by stars, forks, and recent activity
- 📊 **Commit timeline** — activity over time
- 🔄 **Auto-refresh** — data cached and refreshed every hour

## Setup

```bash
git clone https://github.com/nki9i/github-stats-dashboard
cd github-stats-dashboard
pip install -r requirements.txt

# Create a GitHub Personal Access Token (read:user, public_repo scopes)
# https://github.com/settings/tokens
export GITHUB_TOKEN=your_token_here
export GITHUB_USERNAME=nki9i

streamlit run dashboard.py
```

## Screenshots

Dashboard shows:
- Contribution grid (GitHub-style heatmap)
- Language pie chart
- Star/fork counts per repo
- Daily commit bar chart

## Tech Stack

Python · Streamlit · GitHub GraphQL API · Plotly · Pandas
