"""Guard the original home page content against editorial loss."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

class Text(HTMLParser):
 def __init__(self):super().__init__();self.parts=[];self.skip=0;self.body=False
 def handle_starttag(self,t,a):
  if t=='body':self.body=True
  if t in ('script','style'):self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip-=1
  if t=='body':self.body=False
 def handle_data(self,d):
  if self.body and not self.skip and d.strip():self.parts.append(' '.join(d.split()))

MASTER_TEXT = ['MB', 'Mark Balakrishnan', 'Projects', 'About', 'GitHub', 'Singapore', 'Personal log', 'Mark', 'Balakrishnan', 'Weekend projects in home automation,', 'AI agents', ', 3D printing and Python — built and documented from Singapore.', 'Currently — a Claude agent that runs my house over WhatsApp', '→', 'Based in', 'Singapore', 'Projects logged', 'Seven', 'Building', 'Home automation & AI', 'Also into', '3D printing', 'The build log', '07 entries · newest first', '01', 'Apr 2026', 'Latest', '· Home automation', 'Home Assistant + NanoClaw', 'A self-hosted Claude agent on WhatsApp, wired into Home Assistant through ha-mcp — it writes automations, reads CCTV, debugs itself, and runs the house from anywhere. No VPN, no port forwarding.', 'Home Assistant', 'NanoClaw', 'Claude Agent SDK', 'MCP', '02', 'Aug 2025 · Home automation', 'Pico Gate Controller', 'A Raspberry Pi Pico W wired across an old 330 MHz gate remote — a relay, a tiny MicroPython web server, and the front gate becomes one more button in Home Assistant. Written in MicroPython.', 'Raspberry Pi Pico W', 'MicroPython', 'Home Assistant', 'Relay', '03', 'Jun 2020 · Raspberry Pi', 'Raspberry Pi MIDI Footswitch', "Four off-the-shelf footswitches on a Pi Zero's GPIO, sending MIDI Control Change messages to an Atomic Amplifire 6 — with short/long-press handling and LED feedback. Written in Python.", 'Raspberry Pi', 'Python', 'MIDI', 'GPIO', '04', 'Dec 2018 · Python', 'Telegram Ethereum Price Bot', 'A Telegram bot that fetches the spot ETH price and the (now-defunct) "Kimchi premium" between Korean and global exchanges. Written in Python.', 'Python', 'Telegram', 'Crypto', '05', 'Aug 2017 · Python', 'Python RSS Reader', 'A lightweight always-on-top desktop ticker built with tkinter and feedparser, polling SGX company announcements and the Straits Times every minute and surfacing the latest entries.', 'Python', 'tkinter', 'feedparser', '06', 'Apr 2017 · 3D printing', 'Plot Clock', "A 3D-printed, servo-driven mechanical arm that writes the time on a small board and wipes it clean once a minute. A remix of Joo's Plot Clock, driven by an Arduino. Built with Alex Lim.", '3D printing', 'Arduino', 'Servos', '07', 'Mar 2017 · 3D printing', 'Assembling a 3D Printer', 'Eight hours over two evenings turning a US$250 FLSUN Kossel Delta kit into a working printer — and learning how every slicer variable depends on all the others. Built with Alex Lim.', '3D printing', 'Delta printer', 'Slic3r', 'About', "Hi, I'm Mark. I keep this site as a place to consolidate what I'm learning and to document the things I build on weekends.", "It's mostly home automation, AI, 3D printing and Python — built and written up from Singapore.", 'Toolbox', 'Used for', 'Python', 'code', 'Claude Agent SDK · MCP', 'AI agents', 'Home Assistant', 'home automation', 'Raspberry Pi · Arduino', 'hardware', 'FLSUN Kossel Delta', '3D printing', 'Elsewhere', 'Links', 'GitHub', '↗', 'Work', '↗', '>_', 'note to self', '>_', 'build something', '© Mark Balakrishnan 2026', 'Privacy: this site uses Google Analytics (GA4), which may set cookies and collect usage data, and is served via Cloudflare.']

class TestHomeContent(unittest.TestCase):
    def test_master_copy_remains(self):
        parser = Text()
        parser.feed((Path(__file__).resolve().parents[1] / "index.html").read_text())
        text = " ".join(parser.parts)
        for original in MASTER_TEXT:
            with self.subTest(original=original):
                self.assertIn(original, text)
