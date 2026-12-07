---
name: Card scan
description: A warm, one-handed phone page that turns a business card into a CRM contact in three steps.
colors:
  ground: "#F6EFE7"
  card: "#FFFFFF"
  well: "#FBF6F0"
  line: "#E4D6C8"
  divider: "#F1E8DE"
  ink: "#2A2420"
  ink-soft: "#5E5249"
  hint: "#736457"
  action: "#E2552D"
  action-press: "#C8461F"
  on-action: "#FFFFFF"
  notice: "#FFF4E0"
  notice-line: "#F0D9A8"
  match: "#EEF3EC"
  match-line: "#C9D9C4"
  error: "#B3261E"
  select: "#F7C9B8"
  dark-ground: "#1A1512"
  dark-card: "#26201C"
  dark-well: "#332B26"
  dark-line: "#4A3F38"
  dark-divider: "#3A322C"
  dark-ink: "#F4ECE3"
  dark-ink-soft: "#D2C6BA"
  dark-hint: "#AE9F92"
  dark-action: "#F0653C"
  dark-action-press: "#D9552E"
  dark-on-action: "#1A1512"
  dark-select: "#7A3A22"
  dark-notice: "#3A2E17"
  dark-notice-line: "#5E4B25"
  dark-match: "#1F2B1E"
  dark-match-line: "#3A5233"
  dark-error: "#FF8A7A"
typography:
  display:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 800
    lineHeight: 1.1
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "19px"
    fontWeight: 800
  button:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 800
  body:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.4
  label:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 700
  chip:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 600
  group:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 800
    lineHeight: 1.2
  small:
    fontFamily: "Nunito, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
rounded:
  field: "14px"
  inset: "16px"
  card: "22px"
  pill: "29px"
  round: "50%"
spacing:
  xs: "4px"
  sm: "8px"
  gap: "10px"
  md: "12px"
  field-x: "14px"
  lg: "16px"
  xl: "22px"
components:
  button-primary:
    backgroundColor: "{colors.action}"
    textColor: "{colors.on-action}"
    typography: "{typography.button}"
    rounded: "{rounded.pill}"
    height: "58px"
    width: "100%"
  button-primary-hover:
    backgroundColor: "{colors.action-press}"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    height: "52px"
    width: "100%"
  card:
    backgroundColor: "{colors.card}"
    rounded: "{rounded.card}"
    padding: "16px"
  input:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.field}"
    padding: "12px 14px"
    height: "50px"
  input-focus:
    backgroundColor: "{colors.card}"
  chip:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink}"
    typography: "{typography.chip}"
    rounded: "{rounded.card}"
    padding: "0 16px"
    height: "44px"
  chip-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.card}"
  notice-read:
    backgroundColor: "{colors.notice}"
    padding: "14px 16px"
  notice-match:
    backgroundColor: "{colors.match}"
    padding: "14px 16px"
  avatar:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.card}"
    rounded: "{rounded.round}"
    size: "52px"
---

# Design System: Card scan

## Overview

**Creative North Star: "Warm App Cards"**

One idea per soft card. A warm linen ground holds white cards with generous rounding and a faint warm shadow; every label is plain language; and exactly one bright colour, orange, appears only on the thing you press next. The page is a three-step phone flow (Scan, Check, Saved), built for one thumb, standing up, often in a dark room, so the system leans on big targets, heavy type and strong ink rather than on decoration.

Density is low and vertical: a single column capped at 430px, cards stacked with small gaps, the primary action a full-width pill at the bottom. Selection is shown by inverting a chip to dark cocoa, never by colour, so orange never has to share its meaning. The same world runs in a light and a dark theme; the dark theme is a warm cocoa night, not a grey inversion.

Two of the three screens are a host form whose markup cannot be changed, so the system is expressed through structure-only styling: tokens are custom properties set at the root and swapped wholesale per theme, and every rule targets the form's fixed structure. The third screen is custom markup that reuses the same tokens.

**Key Characteristics:**
- Warm linen ground, white cards (22px radius), faint warm shadow.
- Dark cocoa ink for text, selected states, focus rings and the step bar.
- Orange reserved for the primary action and focus on pressable controls.
- Nunito at heavy weights (700-800) for headings, labels and buttons.
- Light and dark themes from one token set; default follows the phone, a URL switch can force either.
- Single 430px column, touch targets 44px and up.

## Colors

A warm, low-chroma linen-and-cocoa palette with a single saturated orange.

### Primary
- **Ember Orange** (action; dark theme uses the lighter dark-action): the primary action pill and nothing else at rest. Pressed and hovered states drop to **Burnt Ember** (action-press). Its label colour is **On-Action** (on-action): white in light, cocoa night ink in dark, where the brighter orange needs a dark label. Also used as the focus outline on chips and photo slots, which are themselves pressable.

### Neutral
- **Warm Linen** (ground): page background behind all cards.
- **Paper White** (card): card surfaces, focused inputs, the Saved tick disc.
- **Oat Well** (well): resting input fields, unselected chips, photo-slot wells, the theme switch track, tag pills.
- **Sand Line** (line): dashed photo-slot border, unfilled step-bar segments, disabled button.
- **Crumb Divider** (divider): hairlines between rows in the "What happened" list.
- **Cocoa Ink** (ink): all primary text, selected chips, avatar disc, filled step segments, focus ring on buttons and inputs.
- **Soft Cocoa** (ink-soft): helper lines, group headings on the Check screen, meta text, the Cancel link.
- **Dust Hint** (hint): placeholders (including "Not on the card"), radio rings, muted list icons and sub-lines. Dark enough to read at 14px on white and on Oat Well.
- **Blush Select** (select; dark-select is a deep ember brown): the text-selection highlight, paired with ink text. Themed like every other token.

### Status
- **Read Notice** (notice + notice-line): the card-reading status panel on Check (what Claude read, or what went wrong).
- **Match Sage** (match + match-line): the "Already in Twenty" duplicate panel.
- **Error Red** (error): field validation messages only.

### Named Rules
**The Orange Means Press Rule.** Orange appears only on the primary action (and as the focus outline of pressable controls). Never on headings, icons, borders, status panels or selected states.

**The Invert To Select Rule.** A selected chip or option shows as dark cocoa with light text (light theme) or cream with dark text (dark theme). Selection is never shown in orange or by a checkbox grid.

**The Whole-Set Swap Rule.** Themes swap every token at once at the root. No component carries its own light/dark literal.

## Typography

**Display Font:** Nunito (with system-ui, sans-serif)
**Body Font:** Nunito (with system-ui, sans-serif)

**Character:** One rounded sans at heavy weights. The rounded terminals carry the warmth; the 800 weight keeps it legible in a dim bar.

### Hierarchy
- **Display** (800, 30px, 1.1, -0.01em): the one heading per screen ("Scan a card", "Saved to Twenty").
- **Title** (800, 19px): the saved person's name on the Saved screen.
- **Button** (800, 20px): primary action label; the quiet secondary button drops to 17px.
- **Body** (400, 16px, 1.4-1.45): helper lines, inputs, status panel text (15px inside panels).
- **Label** (700, 16px): field labels and the "What happened" heading.
- **Chip** (600, 15px): chip and option text.
- **Group** (800, 18px, ink): sentence-case group names on Check (Name, Work, Contact...), sitting between the field label and the display heading.
- **Small** (400, 14px): secondary lines and error text; tag pills are 13px at 700.

### Named Rules
**The Sixteen Floor Rule.** Anything the user types or must read to decide is at least 16px. 13-15px is reserved for chips, pills and secondary lines.

**The Big Button Label Rule.** In the light theme white on orange passes contrast only as large text, so the primary label stays at 20px / 800 and never shrinks below 19px bold. The dark theme uses a dark label on the brighter orange instead of white.

## Layout

A single centred column, `min(430px, 100%)` wide, padded 18px top, 16px sides, 32px bottom. Content stacks in cards separated by 10-12px gaps; inside cards, padding is 16px. Each screen opens with a 6px three-segment step bar (filled segments in ink, the rest in line), then the display heading and one helper line.

The host form lays fields on a two-column grid where every item spans both columns by default; only paired items take one column each: the Front/Back photo slots on Scan and one field pair on Check. On Scan, each field sits in its own card; on Check, the whole field list sits in one card whose status notices run full-bleed across its top. The Light/Dark switch sits top-right on Scan, beside the step bar. The Cancel link on Check sits centred below the card.

Spacing steps in use: 4, 8, 10, 12, 14, 16, 22px. Works from 360 to 430px wide.

## Elevation & Depth

Mostly flat, with one soft lift. Cards and the tick disc share a single faint warm shadow; the primary action carries a stronger orange-tinted glow so it reads as the thing to press. Wells, chips and notices are tonal, not shadowed. In the dark theme shadows turn neutral black and the lift comes mainly from the card being lighter than the ground.

### Shadow Vocabulary
- **Card lift** (`box-shadow: 0 4px 14px rgba(80,50,20,.08)`; dark `rgba(0,0,0,.35)`): every card and the Saved tick disc.
- **Action glow** (`box-shadow: 0 6px 16px rgba(226,85,45,.28)`; dark `rgba(0,0,0,.4)`): the primary action pill only. Removed when disabled and on the quiet button.

### Named Rules
**The One Glow Rule.** Only the primary action casts a coloured shadow.

## Shapes

Soft and round throughout, with radius scaled to size: fields and option rows 14px, photo wells 16px, cards and chips 22px, the primary pill 29px (fully round at 58px tall), avatars and the tick disc fully circular. Borders are rare: a 1px tinted hairline between stacked status bands, a 2px dashed edge on empty photo slots (solid ink once a photo is added), a 2px ink outline on the quiet button and on the chosen radio option. No sharp corners anywhere.

## Components

### Buttons
Tactile, thumb-sized, unmistakable.
- **Shape:** full pill (29px radius), full width.
- **Primary:** Ember Orange, On-Action 20px / 800 label (white in light, dark ink in dark), 58px tall, Action glow. One per screen.
- **Hover / Active / Focus:** hover and press darken to Burnt Ember; active scales to 0.98 over 150ms with an ease-out curve; focus shows a 3px ink outline, 3px offset.
- **Disabled:** Sand Line fill, Soft Cocoa label, no glow.
- **Quiet (secondary):** transparent with a 2px ink border, ink 17px label, 52px tall, no glow ("Scan another card").

### Chips
- **Style:** Oat Well pill, 44px tall, 16px side padding, 15px / 600 ink text. Used for multi-choice (Tags) and Yes/No.
- **State:** selected inverts to the cocoa selection pair and gains a 15px tick before the text (an icon mask in the text colour); focus is a 3px orange outline. Pressing scales the chip to 0.97; colour and scale ease over 150ms on the same ease-out curve as the button.
- **Radio variant (Check screen):** full-width 50px rows with 14px radius and a 20px ring on the left; chosen row becomes Paper White with a 2px ink outline and a filled ring.

### Cards / Containers
- **Corner Style:** 22px.
- **Background:** Paper White on Warm Linen.
- **Shadow Strategy:** Card lift (see Elevation).
- **Border:** none.
- **Internal Padding:** 16px.

### Inputs / Fields
- **Style:** Oat Well fill, 1.5px transparent border, 14px radius, 50px min height, 16px text, 12px / 14px padding. Textareas start at 96px.
- **Focus:** fill lifts to Paper White and the border turns ink; no glow.
- **Error:** 14px Error Red text below the field.
- **Labels:** 16px / 700 ink above the field; no required-asterisk.
- **Empty after a read:** when the card was read but a field was not on it, the field stays empty with the placeholder "Not on the card", so a blank is shown as a fact rather than a gap.

### Photo slot (signature)
Two side-by-side wells inside cards, each one large tap target: dashed Sand Line border, 16px radius, 112px tall, a centred 34px line camera icon (themed via a token), and no visible browser file text. Once a photo is added the icon becomes a tick, the border turns solid ink, the label gains an "added" suffix, and a 32px round cocoa clear button sits top-right.

### Status bands (Check)
Full-bleed bands across the top of the Check card, not boxes nested inside it: Read Notice for what was read or failed (takes the card's top corners), then Match Sage for an existing person, split from it by a 1px notice-line hairline. 14px / 16px padding, 16px / 800 heading over 15px text.

### Step bar
A 6px, 3px-radius bar in three segments with small gaps; completed and current steps in ink, the rest in Sand Line. Sits above every screen's heading, 22px clear of it; on Scan the space above it comes from the header's padding, and it stops short of the theme switch.

### Saved summary (signature)
A person card (52px cocoa initials avatar, 19px / 800 name, Soft Cocoa meta, tag pills) followed by a "What happened" card: a plain list of 20px line icons (stroke 2, ink, or Dust Hint when the item was skipped), each line 16px with a 14px Dust Hint sub-line, rows split by Crumb Divider hairlines. A 64px Paper White disc with an ink tick heads the screen. On arrival the disc pops in (scale 0.6 to 1, 500ms) and the tick draws itself after 150ms (450ms), both on the ease-out curve; with reduced motion the tick shows static and fully drawn.

### Theme switch
A small segmented pill (Oat Well track, 19px radius) top-right on Scan with Light and Dark segments, 32px tall, each a 15px sun or moon line icon plus its word; the active segment uses the selection pair.

### Motion
One curve for everything (`cubic-bezier(.16,1,.3,1)`, a quick ease-out), at 150ms for press and state changes. Motion confirms touch (press scale) and success (the Saved tick); nothing moves on its own otherwise, and anything that animates on arrival has a reduced-motion fallback.

## Do's and Don'ts

### Do:
- **Do** keep orange (action / dark-action) to the one primary action per screen and to focus outlines on pressable controls.
- **Do** show selection by inverting to the cocoa selection pair.
- **Do** put one idea per card: Paper White, 22px radius, 16px padding, Card lift.
- **Do** keep touch targets at 44px or taller and typed text at 16px or larger.
- **Do** define every colour as a root token and swap the whole set per theme; test both themes.
- **Do** style the host form by structure only (it strips classes and scripts); reserve custom classes for fully custom screens.

### Don't:
- **Don't** use orange for headings, icons, status panels, borders or selected chips.
- **Don't** use a grey admin form look: no blue buttons, no checkbox grids, no square fields.
- **Don't** add a second coloured shadow; only the primary action glows.
- **Don't** shrink the primary label below large-text size; white on orange in the light theme depends on it.
- **Don't** nest bordered boxes inside a card; status lives in full-bleed bands at the card's edge.
- **Don't** brand the page for any single brand; the palette stays neutral warm.
