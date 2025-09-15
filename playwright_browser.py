#!/usr/bin/env python3

import asyncio
import sys
import random
import time
import json
from pathlib import Path

from playwright.async_api import async_playwright

PROOF_DIR = Path('/var/www/proof')


async def run_visit(url: str, duration: int = 40, proxy_url: str | None = None, viewport: tuple[int, int] | None = None, browser_name: str = 'chromium'):
    proof_site_dir = PROOF_DIR / (url.replace('https://', '').replace('http://', '').split('/')[0])
    proof_site_dir.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        launch_kwargs = {
            'headless': True,
            'args': [
                '--no-sandbox',
                '--disable-dev-shm-usage',
            ]
        }

        context_kwargs = {}
        if proxy_url:
            # Parse proxy into server/username/password and prefer socks5h for remote DNS
            server = proxy_url
            username = None
            password = None
            try:
                # Expect like: scheme://user:pass@host:port
                if '://' in proxy_url and '@' in proxy_url:
                    scheme, rest = proxy_url.split('://', 1)
                    creds, hostport = rest.split('@', 1)
                    if ':' in creds:
                        username, password = creds.split(':', 1)
                    # Force remote DNS for socks
                    if scheme.startswith('socks5'):
                        scheme = 'socks5h'
                    server = f"{scheme}://{hostport}"
                elif proxy_url.startswith('socks5://'):
                    server = proxy_url.replace('socks5://', 'socks5h://', 1)
            except Exception:
                pass
            proxy_dict = {'server': server}
            if username and password:
                proxy_dict['username'] = username
                proxy_dict['password'] = password
            context_kwargs['proxy'] = proxy_dict

        if browser_name == 'firefox':
            browser = await p.firefox.launch(**launch_kwargs)
        elif browser_name == 'webkit':
            browser = await p.webkit.launch(**launch_kwargs)
        else:
            browser = await p.chromium.launch(**launch_kwargs)
        context = await browser.new_context(
            viewport={'width': viewport[0], 'height': viewport[1]} if viewport else None,
            **context_kwargs
        )
        page = await context.new_page()

        t0 = time.time()
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await page.wait_for_timeout(1000 * random.uniform(1.5, 3.0))

            # Some simple human-like actions
            for _ in range(3):
                await page.mouse.wheel(0, random.randint(300, 900))
                await page.wait_for_timeout(1000 * random.uniform(0.5, 1.5))

            # Screenshot mid-visit
            ts = time.strftime('%d-%m-%Y-%H.%M.%S')
            shot_path = proof_site_dir / f'{ts}.jpg'
            await page.screenshot(path=str(shot_path), type='jpeg', quality=70, full_page=True)

            # Continue reading
            remaining = max(0, duration - int(time.time() - t0))
            await page.wait_for_timeout(1000 * random.uniform(remaining * 0.4, remaining * 0.8))

            print(json.dumps({
                'ok': True,
                'final_url': page.url,
                'screenshot': str(shot_path)
            }))
        except Exception as e:
            print(json.dumps({'ok': False, 'error': str(e)}))
        finally:
            await context.close()
            await browser.close()


def main():
    if len(sys.argv) < 2:
        print('Usage: python3 playwright_browser.py <url> [duration] [socks_proxy] [WIDTHxHEIGHT] [BROWSER]')
        sys.exit(1)

    url = sys.argv[1]
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    proxy = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else None
    viewport = None
    if len(sys.argv) > 4 and 'x' in sys.argv[4]:
        w, h = sys.argv[4].split('x')
        viewport = (int(w), int(h))
    browser_name = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else 'chromium'

    asyncio.run(run_visit(url, duration, proxy, viewport, browser_name))


if __name__ == '__main__':
    main()


