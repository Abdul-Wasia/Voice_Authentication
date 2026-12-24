"""Shared visual language for the voice-authentication workspace."""

from html import escape
from urllib.parse import quote

import streamlit as st


_CSS = """
<style>
.block-container {max-width: 1120px; padding-top: 4.25rem; padding-bottom: 3rem;}
.va-signal-field {position: fixed; inset: 0; overflow: hidden; pointer-events: none;
  user-select: none; z-index: 0; color: #16756a;}
.va-signal-field svg {position: absolute; top: -4rem; width: 2.8rem; height: 2.8rem;
  opacity: .32; fill: #e2f3ed; stroke: currentColor; stroke-width: 1.6;
  stroke-linecap: round; stroke-linejoin: round;
  animation: va-signal-fall var(--period) linear var(--delay) infinite;}
.va-signal-field svg:nth-child(odd) {left: var(--edge);}
.va-signal-field svg:nth-child(even) {right: var(--edge);}
@keyframes va-signal-fall {
  from {transform: translateY(0) rotate(-7deg);}
  to {transform: translateY(calc(100vh + 5rem)) rotate(7deg);}
}
@media (max-width: 900px) {
  .va-signal-field svg {width: 1.35rem; height: 1.35rem; --edge: 0% !important; opacity: .18;}
  .va-signal-field svg:nth-child(n+5) {display: none;}
}
@media (prefers-reduced-motion: reduce) {.va-signal-field {display: none;}}
.va-hero {position: relative; isolation: isolate; overflow: hidden; border-radius: 20px;
  padding: clamp(1.4rem, 4vw, 2.5rem); background: linear-gradient(115deg,#102d36,#124f55);}
.va-hero::after {content: ''; position: absolute; z-index: -1; inset: 0 0 0 55%;
  background: repeating-radial-gradient(ellipse at 110% 120%,transparent 0 12px,#88e3cf24 13px 14px,transparent 15px 24px);}
.va-hero small {color: #9be8d6; font-weight: 700; letter-spacing: .16em; font-size: .72rem;}
.va-hero h1 {color: white; letter-spacing: -.045em; line-height: 1.1;
  font-size: clamp(1.9rem,5vw,3.1rem); padding: .6rem 0 .5rem; overflow-wrap: anywhere;}
.va-hero p {color: #deefec; margin: 0; max-width: 62ch;}
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div > [data-testid="stVerticalBlock"]) {border-radius: 16px;}
div[data-testid="stForm"] {background: white; border-radius: 14px;}
[data-testid="stMetric"] {background: white; border: 1px solid #cddedc; border-radius: 14px; padding: .8rem 1rem;}
.va-chip,.va-pill {display: inline-block; padding: .22rem .7rem; border-radius: 20px;
  font-weight: 650; font-size: .8rem; color: #14584f; background: #daf3ec;}
.va-pill-off {color:#902c30; background:#ffe9e8;} .va-pill-warn {color:#745019; background:#fff1cf;}
.va-helper {color:#425d61;} .va-code {border-left: 3px solid #157769; padding: .75rem; background:#eaf7f3;}
section[data-testid="stSidebar"] {background: #fff; border-right: 1px solid #d2dfdd;}
@media (max-width:640px) {.block-container {padding-left: 1rem; padding-right: 1rem;}}
</style>
"""


# Oscilloscope traces and a frequency spectrum, drawn locally without icon fonts.
_TRACES = (
    'M5 20 Q9 5 14 20 T24 20 T34 20',
    'M5 25 H10 V14 H18 V25 H25 V14 H34',
    'M7 26 V22 M12 26 V17 M17 26 V10 M22 26 V14 M27 26 V20 M32 26 V23',
    'M5 25 H16 L19 10 L22 25 H34',
)


def _signal_field() -> str:
    tiles = []
    for i, (edge, period, delay) in enumerate(((2, 24, -7), (5, 28, -16), (7, 31, -23),
                                               (2, 26, -3), (4, 29, -14), (8, 33, -28))):
        tiles.append(f'<svg viewBox="0 0 40 40" focusable="false" style="--edge:{edge}%;'
                     f'--period:{period}s;--delay:{delay}s"><rect x="1" y="4" width="38" '
                     f'height="31" rx="7"/><path fill="none" d="{_TRACES[i % 4]}"/></svg>')
    return '<div class="va-signal-field" aria-hidden="true">' + ''.join(tiles) + '</div>'


def inject_global_styles(show_sidebar: bool = True) -> None:
    if show_sidebar:
        st.markdown(_CSS + _signal_field(), unsafe_allow_html=True)
        return

    # Anchor the landing decorations to the app viewport, outside the narrow
    # Markdown container that holds the access form.
    badges = []
    for i, (trace, label) in enumerate(zip(_TRACES, ("SINE", "PULSE", "SPECTRUM", "IMPULSE"))):
        badges.append(f'<g transform="translate({(8, 68, 24, 56)[i]} {i * 114 + 8})">'
                      '<rect width="70" height="54" rx="10" fill="#e6f4ee" stroke="#9acfc3"/>'
                      f'<path transform="translate(15 0)" d="{trace}" fill="none" stroke="#267568" stroke-width="2"/>'
                      f'<text x="35" y="44" text-anchor="middle" font-family="monospace" font-size="9" fill="#275d56">{label}</text></g>')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 148 456">' + ''.join(badges) + '</svg>'
    landing = """<style>
    .block-container {max-width: 810px;}
    section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display:none;}
    @media (min-width: 850px) {
      .stApp::before, .stApp::after {content: ''; position: fixed; top: 0; bottom: 0;
        width: min(148px, calc((100vw - 760px)/2)); pointer-events: none; z-index: 2;
        background-image: url('data:image/svg+xml,SVG_TILE'); background-size: 100% 456px;
        background-repeat: repeat-y; animation: va-flow 22s linear infinite;}
      .stApp::before {left: max(0px, calc((100vw - 1100px)/4));}
      .stApp::after {right: max(0px, calc((100vw - 1100px)/4)); animation-delay: -10s;}
    }
    @keyframes va-flow {from {background-position: center 0;} to {background-position: center 456px;}}
    @media (prefers-reduced-motion: reduce) {.stApp::before, .stApp::after {animation: none;}}
    </style>"""
    st.markdown(_CSS + landing.replace('SVG_TILE', quote(svg, safe='')), unsafe_allow_html=True)


def hero(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="va-hero"><small>SIGNALS &amp; SYSTEMS LAB</small>'
                f'<h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>', unsafe_allow_html=True)


def helper(text: str) -> None:
    st.markdown(f'<p class="va-helper">{escape(text)}</p>', unsafe_allow_html=True)


def chip(text: str) -> None:
    st.markdown(f'<span class="va-chip">{escape(text)}</span>', unsafe_allow_html=True)


def status_pill(status: str) -> str:
    lowered = status.lower()
    variant = ('ok' if lowered.startswith('available') else 'off'
               if 'unavailable' in lowered or 'not available' in lowered else 'warn')
    return f'<span class="va-pill va-pill-{variant}">{escape(status)}</span>'
