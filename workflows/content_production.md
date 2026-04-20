# Content Production Workflow

Standard operating procedure for producing ad creatives and organic content from script to published post.

## Pipeline Stages

### 1. Script/Brief
**Owner:** Claude (Copywriter Agent)
**Input:** Creative brief from Acquisition Manager or Content Calendar
**Output:** Completed script in `tools/ad_scripts/` or brief in Google Drive

Steps:
- Check the Content Calendar sheet for what's scheduled
- Check the Creative Registry sheet for historical performance (which hooks, CTAs, and formats have worked)
- Reference `docs/agency-voice-guide.md` for tone and messaging
- Write the script using the format defined in `agents/creative/creative-media.md`
- Include hook, body, CTA, text overlays, B-roll suggestions, and 2-3 hook variations
- Save to `tools/ad_scripts/` for ad scripts or Google Drive for one-off briefs
- Update Content Calendar status to "Scripted"

### 2. Review Script
**Owner:** Cole
**Input:** Completed script
**Output:** Approved script (or revision notes)

Steps:
- Cole reviews the script for accuracy, tone, and authenticity
- Check that all stats are current and accurate (3,000+ patients, 200/month, $7M+, 4.9 stars, 250+ reviews)
- Verify the hook feels natural when said out loud
- Approve or send back with notes
- If revisions needed, return to Stage 1

### 3. Film
**Owner:** Cole
**Input:** Approved script
**Output:** Raw footage in Google Drive

Steps:
- Film on phone (vertical 9:16 for Meta Stories/Reels, horizontal 16:9 for YouTube) or camera
- Good lighting, clear audio. UGC style outperforms polished for Meta cold traffic.
- Film the hook 3-5 different ways for testing
- Film any B-roll suggested in the script
- Upload raw footage to Google Drive: `Voice Clone Library/Source Recordings/` or `Client Assets/Raw Footage/`
- Update Content Calendar status to "Filmed"
- Update Filming Schedule tab with Drive link

### 4. Edit
**Owner:** Cole or Editor
**Input:** Raw footage + script with editing directions
**Output:** Final cut(s) ready for review

Steps:
- Follow the script's [CUT TO] and [PAUSE] directions
- Add text overlays as specified in the script
- Add captions/subtitles (required for all video content)
- Create platform-specific versions:
  - Meta Feed: 1:1 or 4:5 aspect ratio, under 60 seconds
  - Meta Stories/Reels: 9:16, under 60 seconds
  - YouTube: 16:9, any length
- If multiple hook variations were filmed, create separate versions for A/B testing
- Export to Google Drive: `Client Assets/Edited/`
- Update Content Calendar status to "Editing"

### 5. QA Review
**Owner:** Claude (Creative Media Agent) + Cole
**Input:** Final cut(s)
**Output:** Approved creative ready for launch

Checklist:
- [ ] Hook grabs attention in first 3 seconds
- [ ] Text overlays are readable on mobile
- [ ] Captions/subtitles are accurate
- [ ] Audio is clear (no background noise, no clipping)
- [ ] CTA is clear and matches the landing page
- [ ] Stats shown are accurate and current
- [ ] No em-dashes in any text overlays or captions
- [ ] Aspect ratio is correct for the target platform
- [ ] Video length is within platform limits
- Update Content Calendar status to "Review"

### 6. Publish
**Owner:** Cole or scheduled via Meta Business Suite
**Input:** Approved creative
**Output:** Live ad or organic post

Steps:
- Upload to the appropriate platform (Meta Ads Manager, YouTube Studio, LinkedIn, Instagram)
- For paid ads: set up in the correct campaign with proper targeting
- For organic: post according to the Content Calendar schedule
- Add tracking UTM parameters to any links
- Update Content Calendar status to "Published"
- Log the creative in the Creative Registry sheet with metadata:
  - Creative ID
  - Hook type
  - CTA type
  - Visual style
  - Platform
  - Launch date
  - Landing page URL

### 7. Track Performance
**Owner:** Claude (Creative Media Agent)
**Input:** Published creative + performance data
**Output:** Performance analysis and optimization recommendations

Steps:
- After 48 hours: check initial metrics (CTR, CPL, view-through rate)
- After 7 days: first performance review. Compare against benchmarks.
- After 14 days: full analysis. Decide: scale, iterate, or kill.
- Update Creative Registry with performance data
- If a hook is winning, create new variations with the same hook and different bodies/CTAs
- If a creative is fatiguing (CPL rising), flag for replacement
- Document learnings in the Creative Registry notes

## Key Metrics to Track

| Metric | Target | Source |
|--------|--------|--------|
| Hook rate (3-second view rate) | >50% | Meta Ads Manager |
| CTR | >2% | Meta Ads Manager |
| Cost per lead | <$25 | Meta Ads Manager |
| Cost per patient acquired | Varies by service | Creative Registry + GHL |
| Speed to lead | <5 minutes | Speed-to-Lead tracker |
| Show rate | >70% | GHL pipeline |
| Close rate | >25% | GHL pipeline |

## File Locations

- Ad scripts: `tools/ad_scripts/`
- Voice guide: `docs/agency-voice-guide.md`
- Creative brief format: `agents/creative/creative-media.md`
- Copy standards: `agents/creative/copywriter.md`
- Organic content plan: `docs/organic-content-plan.md`
- Content Calendar: Google Sheets (managed via `tools/setup_content_calendar.py`)
- Creative Registry: Google Sheets (managed via `tools/setup_creative_registry.py`)
- Raw footage: Google Drive > Voice Clone Library/Source Recordings/
- Edited footage: Google Drive > Client Assets/Edited/
