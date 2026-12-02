from __future__ import annotations

import html
from datetime import datetime
from zoneinfo import ZoneInfo

from .models import Item

SHANGHAI = ZoneInfo("Asia/Shanghai")
FONT_STACK = "-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',Arial,sans-serif"


def _esc(value: str) -> str:
    return html.escape(value or "", quote=True)


def _entry(item: Item, score_info: dict | None) -> str:
    source = _esc(item.source)
    if item.meta:
        source += f" · {_esc(item.meta)}"

    highlight = ""
    blurb = ""
    if score_info:
        if score_info.get("score") == 5:
            highlight = ' &nbsp;<strong style="color:#825400;">⭐ 推荐</strong>'
        text = score_info.get("blurb") or ""
        if text:
            blurb = (
                '<p style="margin:8px 0 0;color:#344054;font-size:15px;'
                f'line-height:1.65;">{_esc(text)}</p>'
            )
    return (
        '<tr><td class="item" style="padding:16px 0;border-bottom:1px solid #e4e9f0;'
        'overflow-wrap:anywhere;word-wrap:break-word;">'
        f'<div style="color:#526278;font-size:13px;line-height:1.45;">{source}{highlight}</div>'
        '<h3 style="margin:5px 0 0;font-size:17px;font-weight:700;line-height:1.45;">'
        f'<a href="{_esc(item.url)}" style="color:#17468d;text-decoration:underline;">'
        f"{_esc(item.title)}</a></h3>"
        f"{blurb}</td></tr>"
    )


def _section(label: str, unit: str, items: list[Item], scores: dict[str, dict]) -> str:
    rows = "".join(_entry(item, scores.get(item.id)) for item in items)
    if not rows:
        rows = (
            '<tr><td style="padding:16px 0;color:#526278;font-size:14px;line-height:1.6;">'
            '今日没有符合条件的条目</td></tr>'
        )
    return f"""<tr><td style="padding:24px 20px 0;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="width:100%;table-layout:fixed;">
        <tr><td bgcolor="#edf3fb" style="padding:10px 12px;background-color:#edf3fb;">
          <h2 style="margin:0;color:#142e50;font-size:17px;line-height:1.5;">
            {label} <span style="color:#526278;font-size:13px;font-weight:400;">{len(items)} {unit}</span>
          </h2>
        </td></tr>
        {rows}
      </table>
    </td></tr>"""


def render_email(
    items: list[Item],
    scores: dict[str, dict] | None,
    cfg: dict,
    now: datetime,
) -> tuple[str, str]:
    local = now.astimezone(SHANGHAI)
    date_label = local.strftime("%m-%d")
    papers = [i for i in items if i.kind == "paper"]
    news = [i for i in items if i.kind == "news"]

    subject = f"AI 日报 {date_label}｜论文 {len(papers)} 篇 · 资讯 {len(news)} 条"
    if scores is None:
        subject += "（未生成摘要）"

    score_by_id = scores or {}
    sources = "、".join(sorted({i.source for i in items})) or "-"
    generated = local.strftime("%Y-%m-%d %H:%M")
    top = next(
        (i for i in items if score_by_id.get(i.id, {}).get("score") == 5),
        None,
    )
    top_blurb = score_by_id[top.id].get("blurb") if top else None
    featured = ""
    if top_blurb:
        featured = f"""<tr><td style="padding:20px 20px 0;">
          <div style="background-color:#f2f6fd;border-left:3px solid #4369a5;padding:12px 14px;
                      color:#243951;font-size:15px;line-height:1.65;overflow-wrap:anywhere;">
            <strong>今日重点</strong><br>{_esc(top_blurb)}
          </div>
        </td></tr>"""

    body = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_esc(subject)}</title>
</head>
<body style="margin:0;padding:0;background-color:#eef2f6;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         bgcolor="#eef2f6" style="width:100%;background-color:#eef2f6;">
    <tr><td align="center" style="padding:16px 8px;">
      <!--[if mso]><table role="presentation" width="600" align="center" cellpadding="0"
      cellspacing="0" border="0"><tr><td><![endif]-->
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             bgcolor="#ffffff" style="width:100%;max-width:600px;table-layout:fixed;
             background-color:#ffffff;font-family:{FONT_STACK};">
        <tr><td bgcolor="#142b4a" style="padding:24px 20px;background-color:#142b4a;color:#ffffff;">
          <div style="color:#c6d6eb;font-size:13px;line-height:1.5;">{local:%Y-%m-%d} · 北京时间</div>
          <h1 style="margin:4px 0 8px;font-size:30px;line-height:1.25;">AI 日报</h1>
          <div style="color:#e0ebf9;font-size:15px;line-height:1.5;">
            今日 {len(papers)} 篇论文 · {len(news)} 条资讯
          </div>
        </td></tr>
        {featured}
        {_section("论文", "篇", papers, score_by_id)}
        {_section("资讯", "条", news, score_by_id)}
        <tr><td style="padding:20px;color:#526278;font-size:13px;line-height:1.65;
                       overflow-wrap:anywhere;">
          生成于 {generated}（北京时间）<br>来源：{_esc(sources)}
        </td></tr>
      </table>
      <!--[if mso]></td></tr></table><![endif]-->
    </td></tr>
  </table>
</body>
</html>"""
    return subject, body
