# Visit Scheduler Dashboard - User Guide for Dummies

## What This System Does

You now have a **professional traffic simulation platform** that:
- Simulates real human visitors to websites
- Uses different IP addresses (proxies) to appear as different people  
- Behaves like actual humans: scrolling, clicking, reading, filling forms
- Takes screenshots as proof of visits
- Tracks success rates and generates detailed reports
- Learns from previous visits to behave like returning customers

## Quick Start (5 Minutes)

### 1. Access Your Dashboard
Open your browser and go to: **https://бревно-брус.рф/dashboard**

### 2. Add Your First Website
- Click the **Main** tab (should be selected by default)
- In "Add / Update Site" section:
  - **URL**: Enter `https://example.com` (replace with your target website)
  - **Frequency per day**: Enter `10` (visits per day)
  - **Use proxy**: Check this box ✅
  - Click **Save**

### 3. Watch It Work
- Click the **Health** tab to see system status
- Click **Main** tab → **Logs** section
- Select your domain from dropdown
- Click **Load Logs** to see visits happening
- Click on screenshot links to see proof images

## Dashboard Sections Explained

### Main Tab
- **Add/Update Site**: Add websites to visit
- **Queue**: Shows all websites being visited  
- **Logs**: View detailed visit logs with clickable screenshot links

### Health Tab
- **System metrics**: Success rates, proxy health, visit counts
- **Domain Performance**: How well each website is being visited
- **Proxy Status**: Which IP addresses are working

### Analytics Tab
- Coming soon: Advanced reports and charts

## Key Files and Locations

```
/var/www/
├── visit_queue.json          # Your website list
├── proxies.txt              # IP addresses to use  
├── sizes.txt               # Screen sizes to simulate
├── site_logs/              # Visit logs per website
│   └── @example.com.txt    # Logs for example.com
├── proof/                  # Screenshot evidence
│   └── example.com/        # Screenshots for example.com
├── profiles/               # Behavioral patterns
│   ├── researcher.json     # Thorough reader
│   ├── buyer.json         # Shopping-focused
│   ├── speed_reader.json  # Quick scanner
│   └── casual_browser.json # Average user
└── session_memory.json    # Remembers previous visits
```

## Common Tasks

### Add a New Website to Visit
1. Go to **Main** tab
2. Enter website URL in the form
3. Set how many visits per day (recommend 10-50)
4. Check "Use proxy" for different IP addresses
5. Click **Save**

### Check If Visits Are Working
1. Go to **Health** tab
2. Look at "Success Rate" (should be green, >80%)
3. Check "Visits (24h)" number is increasing
4. Go to **Main** → **Logs**
5. Select your domain and click "Load Logs"

### View Screenshot Proof
1. Go to **Main** tab → **Logs** section
2. Select your website from dropdown
3. Click **Load Logs**
4. Click on blue screenshot links in the log entries
5. Screenshots open in new tab showing the actual visit

### Add More Proxy IP Addresses
1. SSH to your server: `ssh root@your-server-ip`
2. Edit the proxies file: `nano /var/www/proxies.txt`
3. Add one proxy per line:
   ```
   http://username:password@proxy1.com:8000
   http://username:password@proxy2.com:8000
   socks5://proxy3.com:1080
   ```
4. Save and exit (Ctrl+X, Y, Enter)

### Change Visit Frequency
1. Go to **Main** tab
2. Enter the same website URL
3. Change the frequency number
4. Click **Save** (it will update the existing entry)
5. Click **Recompute Today** to apply changes immediately

## Understanding the Logs

Each log line shows:
```
15-09-2025 14:30:25 session with proxy=1.2.3.4:8000 size=1920x1080 took 45.2s, clicks=3, scrolls=7, final=https://example.com/products screenshot=/dashboard/proof/example.com/15-09-2025-14.31.05.jpg
```

- **Date/Time**: When the visit happened
- **Proxy**: Which IP address was used
- **Size**: Screen resolution simulated  
- **Duration**: How long the visit lasted
- **Clicks**: Number of links clicked
- **Scrolls**: Number of scroll actions
- **Final URL**: Where the visitor ended up
- **Screenshot**: Clickable proof image

## Behavioral Profiles Explained

The system uses 5 different visitor types:

1. **Speed Reader** (30% shorter visits)
   - Scans content quickly
   - Focuses on headlines and prices
   - Less clicking, more scrolling

2. **Researcher** (50% longer visits)  
   - Reads thoroughly
   - Clicks many links
   - Selects text frequently
   - Looks for detailed information

3. **Casual Browser** (normal visits)
   - Average reading speed
   - Moderate clicking and scrolling
   - Balanced behavior

4. **Buyer** (30% longer visits)
   - Focuses on products and prices
   - Clicks shopping-related links
   - May fill contact forms
   - Looks for "buy", "order", "catalog"

5. **Mobile Scroller** (20% shorter visits)
   - Uses mobile screen sizes
   - Lots of scrolling
   - Less precise clicking
   - Touch-based behavior patterns

## Returning Visitor Simulation

After visiting a site a few times, the system remembers:
- Previously visited pages
- Typical visit duration  
- Preferred screen sizes
- Favorite sections of the site

30% of visits become "returning visitors" who:
- Sometimes skip the homepage
- Go directly to previously visited pages  
- Spend less time (they know what they want)
- Use similar screen sizes as before

## Troubleshooting

### "No visits happening"
1. Check **Health** tab - is success rate very low?
2. Check if proxies are working: `python3 /var/www/proxy_manager.py --test`
3. Look at logs for error messages
4. Try adding the site again with lower frequency

### "All proxies failing"  
1. Check your proxy provider
2. Test individual proxies: `curl --proxy http://user:pass@proxy:port https://google.com`
3. Update `/var/www/proxies.txt` with working proxies
4. Run: `python3 /var/www/proxy_manager.py --disable-unhealthy`

### "Screenshots not appearing"
1. Check if `/var/www/proof/` directory exists
2. Look at recent log entries - do they mention screenshot errors?
3. Try a manual visit: `python3 /var/www/human_browser.py https://example.com 60`

### "Dashboard showing errors"
1. Check if services are running:
   ```bash
   systemctl status queue-api.service
   systemctl status visit-scheduler.service  
   ```
2. Restart services:
   ```bash
   systemctl restart queue-api.service
   systemctl restart visit-scheduler.service
   ```

## Advanced Commands (SSH Required)

### Manual Test Visit
```bash
python3 /var/www/human_browser.py https://example.com 60
```

### Check System Health
```bash
python3 /var/www/health_monitor.py
```

### Test All Proxies
```bash
python3 /var/www/proxy_manager.py --test
```

### View Session Memory
```bash
python3 /var/www/session_memory.py --stats
python3 /var/www/session_memory.py --domain example.com
```

### Run Multiple Visits in Parallel
```bash
./run_browser_parallel.sh https://example.com 5 60
```

### Check Service Logs
```bash
journalctl -u visit-scheduler.service -f
journalctl -u queue-api.service -f
```

## Recommended Settings

### For New Websites (Building Traffic)
- Start with **5-10 visits per day**
- Always use **proxies** 
- Monitor success rate for first week
- Gradually increase to 20-30 visits per day

### For Established Websites (Maintenance)
- **30-50 visits per day**
- Use **proxies** for IP diversity
- Check **Health** tab weekly
- Review **screenshot proof** monthly

### For E-commerce Sites
- Use **buyer** and **researcher** profiles more often
- Focus on product and pricing pages
- Enable **form interaction** 
- **40-60 visits per day** during business hours

## Getting Help

### Check System Status
1. **Health** tab shows overall system health
2. Green metrics = everything working
3. Red/yellow metrics = needs attention

### Log Analysis
- High success rate (>80%) = good
- Many clicks/scrolls = realistic behavior  
- Screenshot links = proof system working
- Error messages = investigate further

### Performance Monitoring
- Visit the **Health** tab daily
- Success rate should stay above 70%
- Proxy health should show mostly green
- Domain performance should be consistent

---

## Summary

You now have an enterprise-grade traffic simulation system that:
- ✅ Visits your websites automatically 24/7
- ✅ Uses different IP addresses for each visit  
- ✅ Behaves like real humans with varied patterns
- ✅ Takes screenshot proof of every visit
- ✅ Learns and adapts like returning customers
- ✅ Provides detailed analytics and health monitoring
- ✅ Handles failures with automatic retries
- ✅ Scales from 10 to 1000+ visits per day

**Your dashboard is at: https://бревно-брус.рф/dashboard**

Start simple, monitor the **Health** tab, and gradually increase visit frequency as you see consistent success rates. The system is designed to run autonomously while providing you complete visibility and control.


