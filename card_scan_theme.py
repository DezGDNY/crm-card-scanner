"""Light/dark "Warm App Cards" theme for the Card scan pages (n8n custom CSS).

Design system: DESIGN.md (tokens, rules, components).
n8n strips classes and scripts from form HTML, so screens 1-2 are styled by
structure only; screen 3 (Saved) is custom HTML and uses the cs-* classes below.

Theme modes: "auto" follows the phone (prefers-color-scheme); "light"/"dark" force it.
On screen 1 the mode comes from the hidden `theme` field (?theme=dark in the URL).
"""

LIGHT = ("--cs-ground:#F6EFE7;--cs-card:#FFFFFF;--cs-well:#FBF6F0;--cs-line:#E4D6C8;"
         "--cs-ink:#2A2420;--cs-ink2:#5E5249;--cs-hint:#736457;--cs-action:#E2552D;--cs-action-press:#C8461F;"
         "--cs-notice:#FFF4E0;--cs-notice-line:#F0D9A8;--cs-match:#EEF3EC;--cs-match-line:#C9D9C4;"
         "--cs-sel-bg:#2A2420;--cs-sel-fg:#FFFFFF;--cs-error:#B3261E;--cs-on-action:#FFFFFF;--cs-select:#F7C9B8;--cs-select-fg:#2A2420;--cs-cam:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%232A2420' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 8h3l2-3h6l2 3h3v11H4z'/%3E%3Ccircle cx='12' cy='13' r='3.5'/%3E%3C/svg%3E\");--cs-tick:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%232A2420' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12.5l4.5 4.5L19 7.5'/%3E%3C/svg%3E\");--cs-divider:#F1E8DE;"
         "--cs-shadow:0 4px 14px rgba(80,50,20,.08);--cs-btn-shadow:0 6px 16px rgba(226,85,45,.28);"
         "--sw-l-bg:#2A2420;--sw-l-fg:#FFFFFF;--sw-d-bg:transparent;--sw-d-fg:#5E5249;color-scheme:light;")
DARK = ("--cs-ground:#1A1512;--cs-card:#26201C;--cs-well:#332B26;--cs-line:#4A3F38;"
        "--cs-ink:#F4ECE3;--cs-ink2:#D2C6BA;--cs-hint:#AE9F92;--cs-action:#F0653C;--cs-action-press:#D9552E;"
        "--cs-notice:#3A2E17;--cs-notice-line:#5E4B25;--cs-match:#1F2B1E;--cs-match-line:#3A5233;"
        "--cs-sel-bg:#F4ECE3;--cs-sel-fg:#1A1512;--cs-error:#FF8A7A;--cs-on-action:#1A1512;--cs-select:#7A3A22;--cs-select-fg:#F4ECE3;--cs-cam:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23F4ECE3' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 8h3l2-3h6l2 3h3v11H4z'/%3E%3Ccircle cx='12' cy='13' r='3.5'/%3E%3C/svg%3E\");--cs-tick:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23F4ECE3' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12.5l4.5 4.5L19 7.5'/%3E%3C/svg%3E\");--cs-divider:#3A322C;"
        "--cs-shadow:0 4px 14px rgba(0,0,0,.35);--cs-btn-shadow:0 6px 16px rgba(0,0,0,.4);"
        "--sw-l-bg:transparent;--sw-l-fg:#D2C6BA;--sw-d-bg:#F4ECE3;--sw-d-fg:#1A1512;color-scheme:dark;")

FONT = "@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&display=swap');"


def theme_vars(mode, hidden_input=None):
    css = f":root{{{LIGHT}}}"
    if mode == "dark":
        return css + f":root{{{DARK}}}"
    if mode == "light":
        return css
    css += f"@media (prefers-color-scheme: dark){{:root{{{DARK}}}}}"
    if hidden_input:  # screen 1: the ?theme= switch overrides the phone setting
        sel = f'input[name="{hidden_input}"]'
        css += f':root:has({sel}[value="light"]){{{LIGHT}}}:root:has({sel}[value="dark"]){{{DARK}}}'
    return css


def steps(n):
    seg = ["var(--cs-ink)" if i < n else "var(--cs-line)" for i in range(3)]
    return (f"linear-gradient(90deg,{seg[0]} 0 32%,transparent 32% 34%,{seg[1]} 34% 66%,"
            f"transparent 66% 68%,{seg[2]} 68% 100%)")


BASE = """
:root{--cs-tick-m:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 12.5l4.5 4.5L19 7.5'/%3E%3C/svg%3E")}
html,body{background:var(--cs-ground)!important;color:var(--cs-ink);font-family:Nunito,system-ui,sans-serif!important}
::selection{background:var(--cs-select);color:var(--cs-select-fg)}
.container{width:min(430px,100%)!important;padding:18px 16px 32px!important;text-align:left!important;min-height:100vh;border:0!important;box-shadow:none!important}
.card{background:transparent!important;border:0!important;box-shadow:none!important;padding:0!important;margin:0!important;border-radius:0!important}
form.card{position:relative!important}
.form-header h1{font-size:30px!important;font-weight:800!important;color:var(--cs-ink)!important;letter-spacing:-.01em;line-height:1.1!important}
.form-header p{color:var(--cs-ink2)!important;font-size:16px!important;padding-top:6px!important;line-height:1.4}
.inputs-wrapper{padding:14px 0 10px!important;display:grid!important;grid-template-columns:1fr 1fr;gap:10px}
.inputs-wrapper>*{grid-column:1/-1;min-width:0}
form label{color:var(--cs-ink)!important;font-size:16px!important;font-weight:700!important;padding-bottom:8px!important;font-family:inherit}
label.form-required::after{content:""!important}
form .form-input{background:var(--cs-well)!important;border:1.5px solid transparent!important;border-radius:14px!important;min-height:50px;font-size:16px!important;color:var(--cs-ink)!important;font-family:inherit!important;padding:12px 14px!important}
form .form-input:focus{border-color:var(--cs-ink)!important;background:var(--cs-card)!important;outline:none}
textarea.form-input{min-height:96px;line-height:1.45;resize:vertical}
/* Dropdowns match the text boxes (n8n wraps each <select> in .select-input) */
form .select-input{position:relative;background:var(--cs-well)!important;border:1.5px solid transparent!important;border-radius:14px!important;min-height:50px}
form .select-input:focus-within{border-color:var(--cs-ink)!important;background:var(--cs-card)!important}
form .select-input::after{content:"";position:absolute;right:19px;top:50%;width:8px;height:8px;margin-top:-6px;border-right:2px solid var(--cs-ink);border-bottom:2px solid var(--cs-ink);transform:rotate(45deg);pointer-events:none}
form select{-webkit-appearance:none;appearance:none;background:transparent!important;min-height:50px;font-size:16px!important;color:var(--cs-ink)!important;font-family:inherit!important;padding:12px 44px 12px 14px!important;cursor:pointer}
form select option{background:var(--cs-card);color:var(--cs-ink)}
::placeholder{color:var(--cs-hint)!important;opacity:1!important}
.error-hidden{display:none!important;color:var(--cs-error)!important;font-size:14px!important;padding:6px 0 0!important}
.error-hidden.error-show{display:block!important;visibility:visible}
#submit-btn{height:58px!important;border-radius:29px!important;background:var(--cs-action)!important;color:var(--cs-on-action)!important;font-size:20px!important;font-weight:800!important;font-family:inherit!important;box-shadow:var(--cs-btn-shadow);margin-top:4px;transition:transform .15s cubic-bezier(.16,1,.3,1),background-color .15s}
#submit-btn:hover{opacity:1!important;background:var(--cs-action-press)!important}
#submit-btn:active{transform:scale(.98)}
form:has(input[placeholder="Paste the link here"]:not(:placeholder-shown)) #submit-btn{font-size:0!important}
form:has(input[placeholder="Paste the link here"]:not(:placeholder-shown)) #submit-btn::after{content:"Read link";font-size:20px}
form:has(.clear-button[style*="inline-block"]) #submit-btn{font-size:0!important}
form:has(.clear-button[style*="inline-block"]) #submit-btn::after{content:"Read card";font-size:20px}
#submit-btn:focus-visible{outline:3px solid var(--cs-ink);outline-offset:3px}
#submit-btn:disabled{background:var(--cs-line)!important;color:var(--cs-ink2)!important;box-shadow:none}
#submit-btn span svg{fill:var(--cs-on-action)!important}
.multiselect-option:active label{transform:scale(.97)}
.multiselect-option label{transition:background-color .15s,color .15s,transform .15s cubic-bezier(.16,1,.3,1)!important}
.multiselect{display:flex!important;flex-wrap:wrap;gap:8px;padding:0!important}
.multiselect-option{padding:0!important;position:relative;display:block!important}
.multiselect-option input{position:absolute!important;inset:0;width:100%!important;height:100%!important;margin:0;opacity:0;cursor:pointer;z-index:1}
.multiselect-option label{padding:0 16px!important;min-height:44px;display:flex!important;align-items:center;border-radius:22px;background:var(--cs-well);color:var(--cs-ink)!important;font-weight:600!important;font-size:15px!important;transition:background-color .15s,color .15s}
.multiselect-option input:checked+label{background:var(--cs-sel-bg)!important;color:var(--cs-sel-fg)!important}
.multiselect-option input:focus-visible+label{outline:3px solid var(--cs-action);outline-offset:2px}
.multiselect:not([data-radio-select]) .multiselect-option input:checked+label::before{content:'';width:15px;height:15px;margin-right:6px;background:currentColor;-webkit-mask:var(--cs-tick-m) center/contain no-repeat;mask:var(--cs-tick-m) center/contain no-repeat}
div.html{color:var(--cs-ink)!important;font-size:16px!important}
div.html a{color:var(--cs-ink)!important}
"""

SCAN = """
.form-header{padding-top:16px!important}
.form-header::before{content:"";display:block;height:6px;border-radius:3px;margin:0 160px 22px 0;background:STEPS}
.inputs-wrapper>div:not(.html){background:var(--cs-card);border-radius:22px;padding:16px;box-shadow:var(--cs-shadow)}
.inputs-wrapper>.html:first-child{position:absolute;top:0;right:0;padding:3px;margin:0;background:var(--cs-well);border-radius:19px;z-index:2}
.inputs-wrapper>.html:first-child div{display:flex}
.inputs-wrapper>.html:first-child a{margin:0!important;min-width:60px;height:32px;padding:0 12px;border-radius:16px;display:flex;align-items:center;justify-content:center;font-size:14px!important;font-weight:700!important;text-decoration:none}
.inputs-wrapper>.html:first-child a:first-child{background:var(--sw-l-bg);color:var(--sw-l-fg)!important}
.inputs-wrapper>.html:first-child a:last-child{background:var(--sw-d-bg);color:var(--sw-d-fg)!important}
.inputs-wrapper>.html:first-child a::before{content:'';width:15px;height:15px;margin-right:5px;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='4'/%3E%3Cpath d='M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='4'/%3E%3Cpath d='M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4'/%3E%3C/svg%3E") center/contain no-repeat}
.inputs-wrapper>.html:first-child a:last-child::before{-webkit-mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z'/%3E%3C/svg%3E");mask-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z'/%3E%3C/svg%3E")}
.inputs-wrapper>.file-input-wrapper{grid-column:auto;display:block!important;padding:12px!important}
.file-input-wrapper label{text-align:center!important}
input[type=file]{display:block;width:100%;height:112px;border:2px dashed var(--cs-line)!important;border-radius:16px!important;background:var(--cs-well) var(--cs-cam) center/34px no-repeat!important;padding:0!important;color:transparent!important;font-size:0!important;cursor:pointer;overflow:hidden}
input[type=file]::file-selector-button{display:block;width:100%;height:112px;margin:0;border:0;background:transparent;color:transparent;cursor:pointer}
input[type=file]:focus-visible{outline:3px solid var(--cs-action);outline-offset:2px}
.file-input-wrapper:has(.clear-button[style*="inline-block"]) input[type=file]{border-style:solid!important;border-color:var(--cs-ink)!important;background-image:var(--cs-tick)!important}
.clear-button{top:auto!important;bottom:20px!important;right:20px!important;transform:none!important;width:32px!important;height:32px!important;line-height:32px!important;border-radius:16px!important;background:var(--cs-sel-bg)!important;color:var(--cs-sel-fg)!important;font-size:18px!important}
"""

REVIEW = """
.form-header::before{content:"";display:block;height:6px;border-radius:3px;margin:16px 0 22px;background:STEPS}
form.card{padding-bottom:64px!important}
.inputs-wrapper{background:var(--cs-card);border-radius:22px;padding:16px!important;box-shadow:var(--cs-shadow);margin-bottom:12px;row-gap:12px}
.inputs-wrapper>.html:has(h4){background:var(--cs-notice);margin:-16px -16px 0;padding:14px 16px;border-radius:22px 22px 0 0}
.inputs-wrapper>.html:has(h5){background:var(--cs-match);margin:-12px -16px 0;padding:14px 16px;border-top:1px solid var(--cs-notice-line)}
div.html h4,div.html h5{font-size:16px!important;font-weight:800!important;color:var(--cs-ink)!important;margin:0 0 4px!important;line-height:1.3!important}
div.html p{font-size:15px!important;line-height:1.45!important;margin:0 0 4px!important;color:var(--cs-ink)!important}
div.html h3{font-size:18px!important;font-weight:800!important;color:var(--cs-ink)!important;margin:12px 0 -4px!important;line-height:1.2!important}
.multiselect[data-radio-select]{flex-direction:column}
.multiselect[data-radio-select] .multiselect-option label{border-radius:14px;min-height:50px;padding-left:46px!important;position:relative}
.multiselect[data-radio-select] .multiselect-option label::before{content:"";position:absolute;left:16px;top:50%;width:20px;height:20px;margin-top:-10px;border-radius:50%;border:2px solid var(--cs-hint);box-sizing:border-box}
.multiselect[data-radio-select] .multiselect-option input:checked+label{background:var(--cs-card)!important;color:var(--cs-ink)!important;outline:2px solid var(--cs-ink)}
.multiselect[data-radio-select] .multiselect-option input:checked+label::before{border:6px solid var(--cs-ink)}
.inputs-wrapper>.html:last-child{position:absolute;left:0;right:0;bottom:6px;text-align:center}
.inputs-wrapper>.html:last-child a{display:inline-flex;align-items:center;min-height:48px;font-size:16px!important;font-weight:700!important;color:var(--cs-ink2)!important;text-underline-offset:4px}
"""

SAVED = """
body{display:block!important;margin:0}
.cs{max-width:430px;margin:0 auto;padding:18px 16px 32px;font-family:Nunito,system-ui,sans-serif;color:var(--cs-ink)}
.cs-steps{height:6px;border-radius:3px;margin:16px 0 22px;background:STEPS}
.cs-head{text-align:center;margin-bottom:14px}
.cs-tick{width:64px;height:64px;border-radius:50%;background:var(--cs-card);box-shadow:var(--cs-shadow);display:flex;align-items:center;justify-content:center;margin:0 auto 12px}
.cs-tick svg{width:32px;height:32px}
.cs-tick{animation:cs-pop .5s cubic-bezier(.16,1,.3,1) both}.cs-tick path{stroke-dasharray:24;stroke-dashoffset:24;animation:cs-draw .45s .15s cubic-bezier(.16,1,.3,1) forwards}
@keyframes cs-pop{from{transform:scale(.6);opacity:.4}to{transform:scale(1);opacity:1}}@keyframes cs-draw{to{stroke-dashoffset:0}}
@media (prefers-reduced-motion:reduce){.cs-tick,.cs-tick path{animation:none;stroke-dashoffset:0}}
.cs h1{font-size:30px;font-weight:800;letter-spacing:-.01em;line-height:1.1;margin:0}
.cs-sub{font-size:16px;color:var(--cs-ink2);margin:6px 0 0}
.cs-card{background:var(--cs-card);border-radius:22px;padding:16px;margin-bottom:10px;box-shadow:var(--cs-shadow)}
.cs-person{display:flex;align-items:center;gap:14px}
.cs-avatar{width:52px;height:52px;border-radius:50%;background:var(--cs-sel-bg);color:var(--cs-sel-fg);font-weight:800;font-size:19px;display:flex;align-items:center;justify-content:center;flex:none}
.cs-name{font-weight:800;font-size:19px;overflow-wrap:anywhere}
.cs-meta{color:var(--cs-ink2);font-size:15px;margin-top:2px;overflow-wrap:anywhere}
.cs-pill{display:inline-flex;margin:8px 6px 0 0;padding:4px 12px;border-radius:14px;background:var(--cs-well);font-size:13px;font-weight:700}
.cs-q{font-size:16px;font-weight:700;margin:0 0 10px}
.cs-did{list-style:none;padding:0;margin:0}
.cs-did li{display:flex;gap:12px;align-items:flex-start;padding:10px 0;font-size:16px;line-height:1.4;border-top:1px solid var(--cs-divider)}
.cs-did li:first-child{border-top:0;padding-top:0}
.cs-did svg{flex:none;width:20px;height:20px;margin-top:1px}
.cs-did small{display:block;color:var(--cs-hint);font-size:14px;overflow-wrap:anywhere}
.cs-btn{display:flex;align-items:center;justify-content:center;width:100%;min-height:58px;border-radius:29px;background:var(--cs-action);color:var(--cs-on-action);font-size:20px;font-weight:800;text-decoration:none;box-shadow:var(--cs-btn-shadow);box-sizing:border-box;transition:background-color .15s}
.cs-btn:hover{background:var(--cs-action-press)}
.cs-btn.cs-quiet{background:transparent;color:var(--cs-ink);box-shadow:none;border:2px solid var(--cs-ink);min-height:52px;font-size:17px;margin-top:10px}
.cs-btn:focus-visible{outline:3px solid var(--cs-ink);outline-offset:3px}
"""


def css(page, mode, hidden_input=None):
    """page: 'scan' | 'review' | 'saved'; mode: 'auto' | 'light' | 'dark'."""
    step = {"scan": 1, "review": 2, "saved": 3}[page]
    body = {"scan": SCAN, "review": REVIEW, "saved": SAVED}[page]
    return " ".join((FONT + theme_vars(mode, hidden_input) + BASE + body).replace("STEPS", steps(step)).split())
