"""Draw only the contribution counts visible on my signed-out GitHub profile."""
from datetime import date, timedelta
from pathlib import Path
import re
from urllib.request import Request, urlopen


def calendar(html):
    heading = re.search(r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contributions?', html)
    cells = re.findall(r'data-date="([\d-]+)"[^>]*id="(contribution-day-component-\d+-\d+)"', html)
    counts = dict(re.findall(r'for="(contribution-day-component-\d+-\d+)"[^>]*>(No|[\d,]+) contributions? on ', html))
    if not heading or not 365 <= len(cells) <= 372 or len(counts) != len(cells):
        raise ValueError("Incomplete GitHub calendar")
    days = sorted((date.fromisoformat(day), int(counts[key].replace(",", "").replace("No", "0"))) for day, key in cells)
    if any(b[0] - a[0] != timedelta(days=1) for a, b in zip(days, days[1:])):
        raise ValueError("Missing or duplicate date")
    if sum(n for _, n in days) != int(heading[1].replace(",", "")):
        raise ValueError("Daily counts disagree with GitHub")
    return days


def draw(days):
    total = sum(n for _, n in days)
    active = sum(n > 0 for _, n in days)
    peak = max(n for _, n in days)
    start, end = days[0][0], days[-1][0]
    weeks = (len(days) + 6) // 7
    step = 976 / weeks
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 446" role="img" aria-labelledby="title desc">
<title id="title">{total:,} GitHub contributions in the last year</title>
<desc id="desc">{active} active days, {peak} contributions on the busiest day. Each column represents one day from {start} to {end}.</desc>
<defs>
  <linearGradient id="sky" x2="1" y2="1"><stop stop-color="#1a211f"/><stop offset="1" stop-color="#080e12"/></linearGradient>
  <linearGradient id="light" x2="0" y2="1"><stop stop-color="white" stop-opacity=".22"/><stop offset="1" stop-color="#041e32" stop-opacity=".38"/></linearGradient>
</defs>
<style>
text{{font-family:Arial,Helvetica,sans-serif;fill:#f3f5ed}}
.m{{font:600 16px 'Courier New',monospace;letter-spacing:1.3px;fill:#c1cec8}}
.num{{font-weight:700;letter-spacing:-3px}}
.lime{{fill:#d1ff52}}
</style>
<rect width="1160" height="446" rx="24" fill="url(#sky)"/>
<path d="M42 49l13-22h9L51 49zm15 0 12-21 13 21h-9l-4-7-4 7z" fill="#d1ff52"/>
<text x="98" y="44" class="m">ADHITYAN ARVIND</text>
<text x="1115" y="44" class="m" text-anchor="end">{start:%d %b %Y}  /  {end:%d %b %Y}</text>
<path d="M42 68H1118M576 97V171M842 97V171" stroke="#394441"/>
<text x="40" y="158" class="num lime" font-size="92">{total:,}</text>
<text x="324" y="123" font-size="29" font-weight="600">Contributions</text>
<text x="325" y="153" class="m">LAST YEAR</text>
<text x="620" y="140" font-size="52" class="num">{active}</text>
<text x="622" y="170" class="m">ACTIVE DAYS</text>
<text x="890" y="140" font-size="52" class="num">{peak}</text>
<text x="891" y="170" class="m">PEAK DAY</text>''']
    colors = ['#293734', '#306c68', '#25aaa0', '#46dcad', '#9bec68', '#daff61']
    for index in sorted(range(len(days)), key=lambda i: (i % 7, -i)):
        day, count = days[index]
        week, row = divmod(index, 7)
        x, y = round(45 + week * step + row * 13), 303 + row * 11
        ratio = count / max(peak, 1)
        h = round(100 * ratio ** .65)
        color = colors[sum(count > limit for limit in (0, 3, 10, 22, 45))]
        svg.append(f'<g transform="translate({x} {y})" fill="{color}"><title>{day} · {count}</title>')
        if h:
            svg.append(f'<path d="M11 8h16v-{h}H11zM0 0l11 8v-{h}L0 -{h}z"/>'
                       f'<path d="M0 0l11 8v-{h}L0 -{h}z" fill="#071f28" opacity=".52"/>'
                       f'<path d="M11 8h16v-{h}H11z" fill="url(#light)"/>')
        svg.append(f'<path d="M0 -{h}h16l11 8H11z"/></g>')
        if day.day <= 7 and row == 0 and week < weeks - 1:
            svg.append(f'<text class="m" x="{x + 78}" y="419">{day:%b}</text>')
    return '\n'.join(svg + ['</svg>', ''])


if __name__ == '__main__':
    url = 'https://github.com/users/adhityan924/contributions'
    with urlopen(Request(url, headers={'Accept-Language': 'en-US'}), timeout=25) as response:
        days = calendar(response.read().decode())
    print(days[0][0], days[-1][0], sum(n for _, n in days))
    Path(__file__).with_name('activity.svg').write_text(draw(days), encoding='utf-8')
