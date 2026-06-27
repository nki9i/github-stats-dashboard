"""
GitHub Stats Dashboard
Visualizes your GitHub activity using the GraphQL API.
"""
import os
import json
from datetime import datetime, timedelta
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="GitHub Stats", page_icon="📈", layout="wide")

TOKEN = os.environ.get("GITHUB_TOKEN", "")
USERNAME = os.environ.get("GITHUB_USERNAME", "nki9i")

GRAPHQL_URL = "https://api.github.com/graphql"


def gql(query: str, variables: dict = None) -> dict:
    headers = {"Authorization": f"Bearer {TOKEN}"}
    r = requests.post(
        GRAPHQL_URL,
        json={"query": query, "variables": variables or {}},
        headers=headers,
        timeout=15,
    )
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=3600)
def fetch_contributions(username: str) -> pd.DataFrame:
    query = """
    query($username: String!) {
      user(login: $username) {
        contributionsCollection {
          contributionCalendar {
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    data = gql(query, {"username": username})
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    rows = []
    for week in weeks:
        for day in week["contributionDays"]:
            rows.append({"date": day["date"], "count": day["contributionCount"]})
    return pd.DataFrame(rows)


@st.cache_data(ttl=3600)
def fetch_repos(username: str) -> list[dict]:
    query = """
    query($username: String!, $cursor: String) {
      user(login: $username) {
        repositories(first: 50, after: $cursor, ownerAffiliations: OWNER, orderBy: {field: UPDATED_AT, direction: DESC}) {
          nodes {
            name
            description
            stargazerCount
            forkCount
            primaryLanguage { name color }
            updatedAt
            url
            isPrivate
          }
        }
      }
    }
    """
    data = gql(query, {"username": username})
    return data["data"]["user"]["repositories"]["nodes"]


@st.cache_data(ttl=3600)
def fetch_profile(username: str) -> dict:
    query = """
    query($username: String!) {
      user(login: $username) {
        name
        bio
        followers { totalCount }
        following { totalCount }
        repositories { totalCount }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
        }
      }
    }
    """
    return gql(query, {"username": username})["data"]["user"]


def compute_streak(df: pd.DataFrame) -> tuple[int, int]:
    df = df.sort_values("date", ascending=False)
    current = longest = streak = 0
    prev_date = None
    for _, row in df.iterrows():
        d = datetime.strptime(row["date"], "%Y-%m-%d").date()
        if row["count"] > 0:
            if prev_date is None or (prev_date - d).days == 1:
                streak += 1
                if prev_date is None:
                    current = streak
            else:
                streak = 1
            longest = max(longest, streak)
        else:
            if prev_date is not None:
                streak = 0
        prev_date = d
    return current, longest


# ── UI ────────────────────────────────────────────────────────────────────────
if not TOKEN:
    st.error("Set GITHUB_TOKEN environment variable to continue.")
    st.stop()

profile = fetch_profile(USERNAME)
st.title(f"📈 {profile.get('name', USERNAME)}'s GitHub Stats")
if profile.get("bio"):
    st.caption(profile["bio"])

# KPI row
col1, col2, col3, col4, col5 = st.columns(5)
contrib = profile["contributionsCollection"]
col1.metric("Followers", profile["followers"]["totalCount"])
col2.metric("Repos", profile["repositories"]["totalCount"])
col3.metric("Commits (year)", contrib["totalCommitContributions"])
col4.metric("PRs (year)", contrib["totalPullRequestContributions"])
col5.metric("Issues (year)", contrib["totalIssueContributions"])

st.divider()

# Contributions heatmap
contrib_df = fetch_contributions(USERNAME)
contrib_df["date"] = pd.to_datetime(contrib_df["date"])
contrib_df["week"] = contrib_df["date"].dt.isocalendar().week
contrib_df["weekday"] = contrib_df["date"].dt.weekday
contrib_df["month"] = contrib_df["date"].dt.strftime("%b")

current_streak, longest_streak = compute_streak(
    pd.DataFrame({"date": contrib_df["date"].dt.strftime("%Y-%m-%d"), "count": contrib_df["count"]})
)

col1, col2 = st.columns(2)
col1.metric("🔥 Current Streak", f"{current_streak} days")
col2.metric("🏆 Longest Streak", f"{longest_streak} days")

fig_heat = px.density_heatmap(
    contrib_df, x="week", y="weekday", z="count",
    color_continuous_scale="Greens",
    title="Contribution Heatmap (Past Year)",
    labels={"week": "Week", "weekday": "Day", "count": "Contributions"},
)
fig_heat.update_layout(height=250)
st.plotly_chart(fig_heat, use_container_width=True)

st.divider()

# Repos
repos = fetch_repos(USERNAME)
repo_df = pd.DataFrame([
    {
        "repo": r["name"],
        "stars": r["stargazerCount"],
        "forks": r["forkCount"],
        "language": r.get("primaryLanguage", {}) and r["primaryLanguage"].get("name", "Other"),
        "updated": r["updatedAt"][:10],
        "url": r["url"],
    }
    for r in repos if not r["isPrivate"]
])

col1, col2 = st.columns(2)

with col1:
    st.subheader("⭐ Top Repos by Stars")
    top = repo_df.sort_values("stars", ascending=False).head(10)
    fig_stars = px.bar(top, x="stars", y="repo", orientation="h", color="stars",
                       color_continuous_scale="Viridis")
    fig_stars.update_layout(showlegend=False, height=350, yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig_stars, use_container_width=True)

with col2:
    st.subheader("🌐 Languages")
    lang_counts = repo_df["language"].value_counts().reset_index()
    lang_counts.columns = ["language", "count"]
    fig_lang = px.pie(lang_counts, names="language", values="count", hole=0.4)
    fig_lang.update_layout(height=350)
    st.plotly_chart(fig_lang, use_container_width=True)

# Contribution timeline
st.subheader("📅 Contributions Over Time")
monthly = contrib_df.groupby(contrib_df["date"].dt.to_period("M"))["count"].sum().reset_index()
monthly["date"] = monthly["date"].astype(str)
fig_line = px.bar(monthly, x="date", y="count", color="count",
                  color_continuous_scale="Greens", labels={"count": "Contributions"})
fig_line.update_layout(showlegend=False)
st.plotly_chart(fig_line, use_container_width=True)

st.dataframe(repo_df[["repo", "stars", "forks", "language", "updated", "url"]],
             use_container_width=True, hide_index=True)
