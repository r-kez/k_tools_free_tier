import subprocess
import os
import re
import sys
import json
import datetime

class RepositoryGenerator:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.config = config_manager.config
        self.packages_dir = config_manager.get_absolute_path(self.config["packages_dir"])
        self.blender_path = config_manager.get_blender_path()
        self.generate_html = self.config.get("generate_html", True)

    def _generate_beautiful_html(self, data, repo_url):
        """Generates a stunning, modern portfolio-like dashboard matching gyeol.studio aesthetics."""
        gyeol_logo_svg = """<svg viewBox="0 0 2048 2048" class="logo-svg" xmlns="http://www.w3.org/2000/svg" style="fill-rule:evenodd;clip-rule:evenodd;stroke-linejoin:round;stroke-miterlimit:2;height:64px;width:auto;"><g transform="matrix(1,0,0,1,-9468.395026,-6826.158855)"><g id="gyeol-logo" transform="matrix(1,0,0,1,9468.395026,6826.158855)"><rect x="0" y="0" width="2048" height="2048" style="fill:none;"/><clipPath id="_clip1"><rect x="0" y="0" width="2048" height="2048"/></clipPath><g clip-path="url(#_clip1)"><g transform="matrix(1.670908,0,0,1.670908,-418.242519,-687.00969)"><g transform="matrix(1.278467,0,0,1.278467,-139.979456,-379.401783)"><g transform="matrix(0.677329,0,0,0.677329,-6969.370756,-220.260626)"><g transform="matrix(0.127973,0,0,0.127973,10541.915341,1741.215861)"><g transform="matrix(1333,0,0,1333,12666.476428,961.883183)"></g><text x="6903.204px" y="961.883px" style="font-family:'PyeojinGothic-Light', 'Pyeojin Gothic';font-weight:300;font-size:1333px;fill:rgb(244,244,244);">G<tspan x="8241.671px 9457.123px 10602.93px 11960.273px " y="961.883px 961.883px 961.883px 961.883px ">YEOL</tspan></text></g></g><g transform="matrix(0.677329,0,0,0.677329,-7264.262015,-28.386183)"><g transform="matrix(0.127973,0,0,0.127973,10978.288802,1741.215861)"><g transform="matrix(1333,0,0,1333,12473.295568,961.883183)"></g><text x="7096.385px" y="961.883px" style="font-family:'PyeojinGothic-Light', 'Pyeojin Gothic';font-weight:300;font-size:1333px;fill:rgb(244,244,244);">S<tspan x="8022.455px 8952.431px 10028.204px 11068.829px 11515.853px " y="961.883px 961.883px 961.883px 961.883px 961.883px ">TUDIO</tspan></text></g></g><g transform="matrix(1,0,0,1,-7068.204541,-2732.543517)"><circle cx="8088" cy="3830" r="10" style="fill:rgb(235,47,49);"/></g></g><g transform="matrix(53.651144,0,0,53.651144,-158129.93532,-42519.150542)"><path d="M2960.75,811.697L2959.424,811.697L2959.424,806.374L2960.75,806.374L2960.75,811.697ZM2957.385,806.818C2957.385,807.722 2957.199,808.514 2956.827,809.193C2956.455,809.873 2955.906,810.442 2955.179,810.9C2954.453,811.357 2953.556,811.707 2952.488,811.948L2952.039,810.879C2952.919,810.692 2953.651,810.435 2954.235,810.108C2954.82,809.781 2955.251,809.398 2955.53,808.96C2955.808,808.522 2955.947,807.508 2955.947,807.508L2955.947,806.818L2957.385,806.818ZM2956.514,807.858L2952.629,807.858L2952.629,806.818L2956.514,806.818L2956.514,807.858ZM2959.611,808.77L2956.982,808.77L2956.982,807.765L2959.611,807.765L2959.611,808.77ZM2959.558,810.803L2956.906,810.803L2956.906,809.804L2959.558,809.804L2959.558,810.803ZM2960.75,814.917L2955.118,814.917L2955.118,816.354L2953.803,816.354L2953.803,813.929L2959.43,813.929L2959.43,813.158L2953.786,813.158L2953.786,812.124L2960.75,812.124L2960.75,814.917ZM2961.013,816.821L2953.803,816.821L2953.803,815.781L2961.013,815.781L2961.013,816.821Z" style="fill:rgb(245,245,245);fill-rule:nonzero;"/></g></g></g></g></g></svg>"""
        cards_html = []
        all_tags = set()
        
        # Group by ID and sort versions using semantic sorting
        grouped_addons = {}
        for item in data.get("data", []):
            ext_id = item.get("id", "")
            if not ext_id:
                continue
            if ext_id not in grouped_addons:
                grouped_addons[ext_id] = []
            grouped_addons[ext_id].append(item)
            
            for t in item.get("tags", []):
                all_tags.add(t)
                
        def version_key(x):
            v_str = x.get("version", "0.0.0")
            parts = []
            for part in re.split(r'[^0-9]+', v_str):
                if part.isdigit():
                    parts.append(int(part))
            while len(parts) < 4:
                parts.append(0)
            return parts

        for ext_id in grouped_addons:
            grouped_addons[ext_id].sort(key=version_key, reverse=True)
            
        sorted_tags = sorted(list(all_tags))
        
        # Build filter buttons
        filter_buttons = ['<button class="filter-btn active" data-filter="all">All</button>']
        for tag in sorted_tags:
            filter_buttons.append(f'<button class="filter-btn" data-filter="{tag.lower()}">{tag}</button>')
        filter_html = "\n      ".join(filter_buttons)

        # Sort grouped keys by the name of the latest version
        sorted_ext_ids = sorted(
            grouped_addons.keys(),
            key=lambda eid: grouped_addons[eid][0].get("name", "").lower()
        )

        for ext_id in sorted_ext_ids:
            versions = grouped_addons[ext_id]
            latest_item = versions[0]
            
            ext_name = latest_item.get("name", "")
            version = latest_item.get("version", "")
            tagline = latest_item.get("tagline", "")
            tags = latest_item.get("tags", [])
            blender_min = latest_item.get("blender_version_min", "4.2.0")
            website = latest_item.get("website", "#")
            archive_url = latest_item.get("archive_url", "")
            size_bytes = latest_item.get("archive_size", 0)
            
            # Format size
            if size_bytes >= 1024 * 1024:
                size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
            else:
                size_str = f"{size_bytes / 1024:.1f} KB"
                
            # Create tag list HTML
            tags_html = "".join([f'<span class="tag">{t}</span>' for t in tags])
            # Comma-separated lowercased tags for data attribute
            data_tags_str = ",".join([t.lower() for t in tags])
            
            # Form query param link for Blender 4.2+ standard downloading
            download_url = f"{archive_url}?repository=.%2Findex.json&blender_version_min={blender_min}"
            
            # Create version dropdown HTML if there are multiple versions
            version_select_html = ""
            if len(versions) > 1:
                options = []
                for v_item in versions:
                    v_num = v_item.get("version", "")
                    v_size = v_item.get("archive_size", 0)
                    if v_size >= 1024 * 1024:
                        v_size_str = f"{v_size / (1024 * 1024):.1f} MB"
                    else:
                        v_size_str = f"{v_size / 1024:.1f} KB"
                    v_compat = v_item.get("blender_version_min", "4.2.0")
                    v_url = v_item.get("archive_url", "")
                    is_latest = " (latest)" if v_item == latest_item else ""
                    v_dl_url = f"{v_url}?repository=.%2Findex.json&blender_version_min={v_compat}"
                    options.append(f'<option value="{v_dl_url}" data-size="{v_size_str}" data-compat="{v_compat}" data-version="{v_num}">{v_num}{is_latest}</option>')
                version_select_html = f'<select class="version-select" onchange="changeVersion(this)">{"".join(options)}</select>'
            
            # Create alternative links HTML
            alt_links = self.config.get("alternative_links", {}).get(ext_id, {})
            alt_actions_html = []
            for name, url in alt_links.items():
                name_lower = name.lower()
                if "gumroad" in name_lower:
                    icon_svg = """<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="icon-gumroad"><circle cx="12" cy="12" r="10"></circle><path d="M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z"/></svg>"""
                    title_attr = "Buy on Gumroad"
                elif "github" in name_lower:
                    icon_svg = """<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="icon-github"><path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22"></path></svg>"""
                    title_attr = "View on GitHub"
                elif "extensions" in name_lower or "blender" in name_lower:
                    icon_svg = """<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="icon-blender"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path><polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline><line x1="12" y1="22.08" x2="12" y2="12"></line></svg>"""
                    title_attr = "Blender Extensions"
                else:
                    icon_svg = """<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="icon-link"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path></svg>"""
                    title_attr = name
                    
                alt_actions_html.append(f"""
            <a href="{url}" target="_blank" class="btn-website" title="{title_attr}">
              {icon_svg}
            </a>""")
            alt_actions_str = "\n".join(alt_actions_html)
            
            # Generate website link button if it's not already in the alternative links
            website_button_html = ""
            if website and website != "#":
                is_duplicate = False
                def norm(u):
                    u = u.lower().replace("http://", "").replace("https://", "").replace("www.", "").strip("/")
                    if "/tree/" in u:
                        u = u.split("/tree/")[0]
                    return u
                for alt_url in alt_links.values():
                    if norm(website) == norm(alt_url):
                        is_duplicate = True
                        break
                if not is_duplicate:
                    website_button_html = f"""
            <a href="{website}" target="_blank" class="btn-website" title="Visit Website">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                <polyline points="15 3 21 3 21 9"></polyline>
                <line x1="10" y1="14" x2="21" y2="3"></line>
              </svg>
            </a>"""
            
            card_links_html = ""
            if website_button_html or alt_actions_str:
                card_links_html = f"""
        <div class="card-links">
          {website_button_html}
          {alt_actions_str}
        </div>"""
            
            card = f"""
      <div class="extension-card" data-tags="{data_tags_str}">
        <div class="card-header">
          <div class="card-tags">
            {tags_html}
          </div>
          <h3 class="card-title">{ext_name}</h3>
          <div class="card-version-wrapper">
            <div class="card-version">v{version} &bull; {size_str}</div>
            {version_select_html}
          </div>
        </div>
        <p class="card-description">{tagline}</p>
        {card_links_html}
        <div class="card-meta">
          <div class="compatibility">Blender <strong>{blender_min}+</strong></div>
          <div class="card-actions">
            <a href="{download_url}" class="btn-download">
              Download
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="7 10 12 15 17 10"></polyline>
                <line x1="12" y1="15" x2="12" y2="3"></line>
              </svg>
            </a>
          </div>
        </div>
      </div>"""
            cards_html.append(card)
            
        cards_grid_html = "\n".join(cards_html)
        current_year = datetime.datetime.now().year
        
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>K-Tools Extensions Repository</title>
  <link rel="icon" type="image/svg+xml" href="../favicon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@200;300;400;500;600&family=JetBrains+Mono:wght@300;400&display=swap" rel="stylesheet">
  <style>
    :root {{
      --color-bg: #09090b;
      --color-card-bg: rgba(24, 24, 27, 0.4);
      --color-border: rgba(63, 63, 70, 0.4);
      --color-border-hover: rgba(161, 161, 170, 0.6);
      --color-text-primary: #ffffff;
      --color-text-secondary: #a1a1aa;
      --color-text-tertiary: #71717a;
      --color-accent: #f97316;
      --font-sans: 'Outfit', sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }}
    
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}

    body {{
      background-color: var(--color-bg);
      color: var(--color-text-secondary);
      font-family: var(--font-sans);
      padding: 8rem 2rem 4rem 2rem;
      min-height: 100vh;
      line-height: 1.5;
      display: flex;
      flex-direction: column;
      align-items: center;
      overflow-x: hidden;
    }}

    .container {{
      max-width: 1200px;
      width: 100%;
      display: flex;
      flex-direction: column;
      gap: 3rem;
    }}

    /* Header Navigation */
    .main-nav {{
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      z-index: 100;
      background: rgba(9, 9, 11, 0.7);
      backdrop-filter: blur(20px) saturate(180%) brightness(120%);
      -webkit-backdrop-filter: blur(20px) saturate(180%) brightness(120%);
      border-bottom: 1px solid rgba(255, 255, 255, 0.05);
      transition: all 0.3s ease;
    }}

    .indicator-line-h {{
      height: 1px;
      background: linear-gradient(to right, transparent, #3b82f6, transparent);
      filter: drop-shadow(0 0 8px rgba(59, 130, 246, 0.5));
      width: 100%;
      position: absolute;
      bottom: 0;
      left: 0;
    }}

    .nav-container {{
      max-width: 1200px;
      margin: 0 auto;
      padding: 1rem 2rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      width: 100%;
    }}

    .nav-logo {{
      display: flex;
      align-items: center;
      height: 64px;
      width: auto;
      text-decoration: none;
      transition: filter 0.3s ease;
    }}

    .nav-logo:hover {{
      filter: drop-shadow(0 0 6px rgba(255, 255, 255, 0.8));
    }}

    .logo-svg {{
      height: 64px;
      width: auto;
    }}

    .nav-links {{
      display: flex;
      gap: 2rem;
      align-items: center;
    }}

    .nav-link {{
      font-family: var(--font-mono);
      font-size: 0.65rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      font-weight: 500;
      color: #a1a1aa;
      text-decoration: none;
      transition: color 0.3s ease;
    }}

    .nav-link:hover,
    .nav-link.active {{
      color: #ffffff;
    }}

    /* Header */
    header {{
      display: flex;
      flex-direction: column;
      gap: 1rem;
      align-items: flex-start;
      border-bottom: 1px solid var(--color-border);
      padding-bottom: 2.5rem;
    }}

    .subtitle {{
      font-size: 0.75rem;
      letter-spacing: 0.3em;
      text-transform: uppercase;
      color: var(--color-text-tertiary);
      font-weight: 600;
    }}

    h1 {{
      font-size: clamp(2rem, 5vw, 3.5rem);
      font-weight: 200;
      color: var(--color-text-primary);
      letter-spacing: -0.03em;
      line-height: 1.1;
    }}

    .installer-container {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 2rem;
      width: 100%;
    }}

    @media (min-width: 768px) {{
      .installer-container {{
        grid-template-columns: 1.5fr 1fr;
      }}
    }}

    .repo-description {{
      font-size: 1.05rem;
      font-weight: 300;
      color: var(--color-text-secondary);
      max-width: 600px;
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }}

    /* Clipboard component */
    .repo-installer {{
      background: rgba(255, 255, 255, 0.015);
      border: 1px solid var(--color-border);
      border-radius: 16px;
      padding: 2rem;
      display: flex;
      flex-direction: column;
      gap: 1rem;
      backdrop-filter: blur(8px);
    }}

    .repo-installer-title {{
      font-size: 0.7rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      font-weight: 600;
      color: var(--color-text-primary);
    }}

    .repo-input-wrapper {{
      display: flex;
      background: rgba(9, 9, 11, 0.8);
      border: 1px solid var(--color-border);
      border-radius: 9999px;
      overflow: hidden;
      align-items: center;
      padding: 0.25rem;
      transition: border-color 0.3s ease;
    }}

    .repo-input-wrapper:focus-within {{
      border-color: var(--color-text-secondary);
    }}

    .repo-input-wrapper input {{
      background: transparent;
      border: none;
      color: var(--color-text-primary);
      font-family: var(--font-mono);
      font-size: 0.825rem;
      padding: 0.75rem 1.25rem;
      flex-grow: 1;
      outline: none;
      width: 100%;
    }}

    .copy-btn {{
      background: white;
      border: none;
      color: #09090b;
      font-family: var(--font-sans);
      font-size: 0.65rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      font-weight: 600;
      padding: 0.75rem 1.5rem;
      border-radius: 9999px;
      cursor: pointer;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }}

    .copy-btn:hover {{
      background: var(--color-text-secondary);
      transform: scale(1.02);
    }}

    .copy-btn.copied {{
      background: #22c55e;
      color: white;
    }}

    /* Tag Filters */
    .filter-container {{
      display: flex;
      gap: 0.75rem;
      flex-wrap: wrap;
      margin-bottom: 2rem;
      width: 100%;
    }}

    .filter-btn {{
      background: transparent;
      border: 1px solid var(--color-border);
      color: var(--color-text-secondary);
      padding: 0.5rem 1.25rem;
      border-radius: 9999px;
      font-size: 0.65rem;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }}

    .filter-btn:hover {{
      border-color: var(--color-border-hover);
      color: var(--color-text-primary);
    }}

    .filter-btn.active {{
      background-color: white;
      border-color: white;
      color: #09090b;
    }}

    /* Selective Focus Grid */
    .extensions-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
      gap: 1.5rem;
      width: 100%;
    }}

    /* Focus Group effect - Desktop only */
    @media (min-width: 1024px) {{
      .extensions-grid:has(.extension-card:hover) .extension-card:not(:hover) {{
        filter: blur(2px);
        opacity: 0.45;
      }}
    }}

    .extension-card {{
      background: var(--color-card-bg);
      border: 1px solid var(--color-border);
      border-radius: 16px;
      padding: 2.25rem;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 1.5rem;
      transition: all 0.6s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.3s ease, transform 0.3s ease;
      backdrop-filter: blur(12px);
      opacity: 1;
      transform: translateY(0);
    }}

    .extension-card:hover {{
      border-color: rgba(59, 130, 246, 0.4);
      transform: translateY(-4px);
      background: rgba(255, 255, 255, 0.02);
      box-shadow: 0 10px 30px rgba(59, 130, 246, 0.08), 0 0 15px rgba(59, 130, 246, 0.05);
    }}

    .extension-card.hidden {{
      display: none !important;
    }}

    .card-header {{
      display: flex;
      flex-direction: column;
      gap: 0.75rem;
    }}

    .card-tags {{
      display: flex;
      gap: 0.5rem;
      flex-wrap: wrap;
    }}

    .tag {{
      font-size: 0.6rem;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      font-weight: 600;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.06);
      padding: 0.3rem 0.75rem;
      border-radius: 9999px;
      color: var(--color-text-secondary);
    }}

    .card-title {{
      font-size: 1.35rem;
      font-weight: 300;
      color: var(--color-text-primary);
      letter-spacing: -0.01em;
    }}

    .card-version-wrapper {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 0.25rem;
    }}

    .card-version {{
      font-family: var(--font-mono);
      font-size: 0.725rem;
      color: var(--color-text-tertiary);
    }}

    .version-select {{
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.08);
      color: var(--color-text-secondary);
      border-radius: 6px;
      padding: 0.25rem 0.5rem;
      font-family: var(--font-mono);
      font-size: 0.725rem;
      outline: none;
      cursor: pointer;
      transition: all 0.3s ease;
    }}

    .version-select:hover {{
      border-color: var(--color-border-hover);
      color: var(--color-text-primary);
      background: rgba(255, 255, 255, 0.05);
    }}

    .version-select option {{
      background: #18181b;
      color: var(--color-text-secondary);
    }}

    .card-description {{
      font-size: 0.925rem;
      font-weight: 300;
      color: var(--color-text-secondary);
      min-height: 4.5rem;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
      line-height: 1.6;
    }}

    .card-links {{
      display: flex;
      gap: 0.75rem;
      flex-wrap: wrap;
      align-items: center;
      margin-top: -0.5rem;
      margin-bottom: 0.25rem;
    }}

    .card-meta {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-top: 1px solid rgba(255, 255, 255, 0.06);
      padding-top: 1.25rem;
      font-size: 0.75rem;
    }}

    .compatibility {{
      color: var(--color-text-tertiary);
      letter-spacing: 0.05em;
      text-transform: uppercase;
      font-size: 0.65rem;
    }}

    .compatibility strong {{
      color: var(--color-text-secondary);
      font-weight: 600;
    }}

    .card-actions {{
      display: flex;
      gap: 0.75rem;
      align-items: center;
    }}

    .btn-download {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
      background-color: white;
      color: #09090b;
      padding: 0.75rem 1.5rem;
      border-radius: 9999px;
      font-size: 0.625rem;
      text-transform: uppercase;
      letter-spacing: 0.2em;
      font-weight: 600;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      border: 1px solid white;
      text-decoration: none;
    }}

    .btn-download:hover {{
      background-color: #09090b;
      color: white;
      box-shadow: 0 0 20px rgba(255, 255, 255, 0.15);
      transform: scale(1.03);
    }}

    .btn-website {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      background-color: rgba(255, 255, 255, 0.03);
      color: white;
      border-radius: 50%;
      border: 1px solid rgba(255, 255, 255, 0.1);
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      text-decoration: none;
      width: 38px;
      height: 38px;
    }}

    .btn-website:hover {{
      background-color: rgba(255, 255, 255, 0.08);
      border-color: rgba(255, 255, 255, 0.2);
      transform: scale(1.05);
    }}

    footer {{
      border-top: 1px solid var(--color-border);
      padding-top: 2rem;
      margin-top: 6rem;
      display: flex;
      flex-direction: column;
      gap: 1rem;
      align-items: center;
      font-size: 0.75rem;
      color: var(--color-text-tertiary);
      width: 100%;
    }}

    @media (min-width: 768px) {{
      footer {{
        flex-direction: row;
        justify-content: space-between;
      }}
    }}

    footer a {{
      color: var(--color-text-secondary);
      text-decoration: none;
      transition: color 0.2s ease;
    }}

    footer a:hover {{
      color: white;
    }}

    .btn-donate {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
      background: linear-gradient(135deg, #f97316, #ea580c);
      color: white;
      border: none;
      padding: 0.65rem 1.5rem;
      border-radius: 9999px;
      font-size: 0.7rem;
      text-transform: uppercase;
      letter-spacing: 0.15em;
      font-weight: 600;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      text-decoration: none;
      box-shadow: 0 4px 15px rgba(249, 115, 22, 0.25);
      cursor: pointer;
      margin-top: 0.75rem;
      align-self: center;
      width: fit-content;
    }}

    .btn-donate:hover {{
      background: linear-gradient(135deg, #fb923c, #f97316);
      transform: translateY(-2px);
      box-shadow: 0 6px 20px rgba(249, 115, 22, 0.4);
    }}
  </style>
</head>
<body>
  <nav class="main-nav">
    <div class="nav-container">
      <a href="https://gyeol.studio/" class="nav-logo">
        {gyeol_logo_svg}
      </a>
      <div class="nav-links">
        <a href="https://gyeol.studio/" class="nav-link">Home</a>
        <a href="https://gyeol.studio/work" class="nav-link">Work</a>
        <a href="https://r-kez.github.io/k_tools_free_tier/" class="nav-link active">K-Tools</a>
        <a href="https://gyeol.studio/about" class="nav-link">About</a>
        <a href="https://gyeol.studio/contact" class="nav-link">Contact</a>
      </div>
    </div>
    <!-- Technical Indicator Line -->
    <div class="indicator-line-h"></div>
  </nav>

  <div class="container">

    <header>
      <span class="subtitle">Extensions Repository</span>
      <h1>K-Tools Free Extensions</h1>
      <div class="installer-container">
        <div class="repo-description">
          <p>Welcome to the official repository for K-Tools free Blender extensions. You can configure Blender to sync and install these addons automatically.</p>
          <p>To use this repository in Blender, copy the URL on the right and add it to <strong>Blender Preferences > Get Extensions > Repository (+)</strong>.</p>
          <a href="https://kezives.gumroad.com/" target="_blank" class="btn-donate">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>
            </svg>
            Donate
          </a>
        </div>
        <div class="repo-installer">
          <span class="repo-installer-title">Blender Repository URL</span>
          <div class="repo-input-wrapper">
            <input type="text" id="repoUrl" value="{repo_url}" readonly>
            <button class="copy-btn" onclick="copyRepoUrl()">Copy</button>
          </div>
        </div>
      </div>
    </header>

    <div class="filter-container">
      {filter_html}
    </div>

    <main class="extensions-grid">
      {cards_grid_html}
    </main>

    <footer>
      <span>&copy; {current_year} Robert Kezives. All rights reserved.</span>
      <span>Built with Blender Extension Platform &bull; <a href="https://github.com/r-kez/k_tools_free_tier" target="_blank">View GitHub Repo</a></span>
    </footer>
  </div>

  <script>
    function changeVersion(selectElement) {{
      const card = selectElement.closest(".extension-card");
      const option = selectElement.options[selectElement.selectedIndex];
      const version = option.getAttribute("data-version");
      const size = option.getAttribute("data-size");
      const compat = option.getAttribute("data-compat");
      const url = option.value;
      
      card.querySelector(".card-version").innerHTML = `v${{version}} &bull; ${{size}}`;
      card.querySelector(".compatibility strong").textContent = `${{compat}}+`;
      
      const downloadBtn = card.querySelector(".btn-download");
      downloadBtn.href = url;
    }}

    function copyRepoUrl() {{
      const copyText = document.getElementById("repoUrl");
      copyText.select();
      copyText.setSelectionRange(0, 99999);
      navigator.clipboard.writeText(copyText.value);
      
      const copyBtn = document.querySelector(".copy-btn");
      copyBtn.innerText = "Copied!";
      copyBtn.classList.add("copied");
      
      setTimeout(() => {{
        copyBtn.innerText = "Copy";
        copyBtn.classList.remove("copied");
      }}, 2000);
    }}

    // Filter Logic
    const filterBtns = document.querySelectorAll(".filter-btn");
    const cards = document.querySelectorAll(".extension-card");

    filterBtns.forEach(btn => {{
      btn.addEventListener("click", () => {{
        // Remove active class from all buttons
        filterBtns.forEach(b => b.classList.remove("active"));
        btn.classList.add("active");

        const filterValue = btn.getAttribute("data-filter");

        cards.forEach(card => {{
          card.style.opacity = "0";
          card.style.transform = "scale(0.95) translateY(10px)";
        }});

        setTimeout(() => {{
          cards.forEach(card => {{
            const cardTags = card.getAttribute("data-tags").split(",");
            if (filterValue === "all" || cardTags.includes(filterValue)) {{
              card.classList.remove("hidden");
            }} else {{
              card.classList.add("hidden");
            }}
          }});

          setTimeout(() => {{
            cards.forEach(card => {{
              if (!card.classList.contains("hidden")) {{
                card.style.opacity = "1";
                card.style.transform = "scale(1) translateY(0)";
              }}
            }});
          }}, 30);
        }}, 250);
      }});
    }});
  </script>
</body>
</html>"""

    def generate_index(self):
        """Runs the Blender CLI command to generate/update the extensions repository index, supporting nested zip folders."""
        if not os.path.exists(self.packages_dir):
            return False, f"Packages directory does not exist: {self.packages_dir}"
            
        import shutil
        
        # 1. Scan for all ZIP files in subdirectories and collect mapping of zip_name -> addon_id
        zip_to_id = {}
        for root, dirs, files in os.walk(self.packages_dir):
            if root == self.packages_dir:
                continue
            addon_id = os.path.basename(root)
            for file in files:
                if file.endswith(".zip"):
                    zip_to_id[file] = addon_id
                    
        # 2. Copy the zip files to the root of packages_dir temporarily
        copied_files = []
        for zip_name, addon_id in zip_to_id.items():
            src_path = os.path.join(self.packages_dir, addon_id, zip_name)
            dest_path = os.path.join(self.packages_dir, zip_name)
            try:
                shutil.copy2(src_path, dest_path)
                copied_files.append(dest_path)
            except Exception as e:
                # Clean up any copied files before failing
                for f in copied_files:
                    try: os.remove(f)
                    except: pass
                return False, f"Failed to temporarily copy {zip_name} to root: {e}"
                
        # 3. Build and run Blender server-generate command
        cmd = [
            self.blender_path,
            "--command",
            "extension",
            "server-generate",
            f"--repo-dir={self.packages_dir}"
        ]
        
        if self.generate_html:
            cmd.append("--html")
            
        print(f"Generating repository index via: {' '.join(cmd)}")
        
        blender_success = False
        blender_error = ""
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0:
                blender_success = True
            else:
                blender_error = f"Blender CLI failed with code {result.returncode}.\nStderr: {result.stderr}"
        except FileNotFoundError:
            blender_error = f"Blender executable could not be executed at '{cmd[0]}'."
        except Exception as e:
            blender_error = f"Unexpected error running Blender CLI: {e}"
            
        # 4. Always clean up the temporary root zip files
        for f in copied_files:
            try:
                os.remove(f)
            except Exception as e:
                print(f"Warning: Failed to remove temporary file {f}: {e}", file=sys.stderr)
                
        if not blender_success:
            return False, blender_error
            
        # 5. Post-process the generated index.json
        index_path = os.path.join(self.packages_dir, "index.json")
        if not os.path.exists(index_path):
            return False, "Blender completed successfully, but index.json was not found."
            
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            for item in data.get("data", []):
                ext_id = item.get("id")
                archive_url = item.get("archive_url")
                if ext_id and archive_url:
                    filename = os.path.basename(archive_url)
                    # Point to the subfolder directory
                    item["archive_url"] = f"./{ext_id}/{filename}"
                    
            with open(index_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            return False, f"Failed to post-process index.json: {e}"
            
        # 6. Post-process the generated index.html if it exists
        html_path = os.path.join(self.packages_dir, "index.html")
        if self.generate_html and os.path.exists(html_path):
            try:
                # Resolve Repository URL
                repo_url = "https://r-kez.github.io/k_tools_free_tier/packages/index.json"
                try:
                    from core.git import GitClient
                    git_client = GitClient(self.config_manager)
                    if git_client.is_git_repository():
                        res = git_client._run_git(["remote", "get-url", git_client.remote])
                        if res.returncode == 0:
                            remote_url = res.stdout.strip()
                            import re
                            match = re.search(r'github\.com[:/]([^/]+)/([^.]+)(?:\.git)?', remote_url)
                            if match:
                                user = match.group(1)
                                repo = match.group(2)
                                repo_url = f"https://{user}.github.io/{repo}/packages/index.json"
                except Exception:
                    pass

                beautiful_html = self._generate_beautiful_html(data, repo_url)
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(beautiful_html)
            except Exception as e:
                print(f"Warning: Failed to post-process index.html: {e}", file=sys.stderr)
                
        return True, f"Repository index successfully generated at: {index_path} (nested subfolders configured)"
