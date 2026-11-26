# VoterVoice Naija: Accessibility, UI/UX Specification & User Journey Maps

> **Official Competition Track:** #AI4Elections Hackathon (Rise Networks) — **Track 3: Inclusive and Multilingual Electoral / Civic Technology**  
> **Author:** Martha Onweye (Accessibility UI/UX & Web Simulator Engineer, Team Zeniva)  
> **Supervised by:** Adeyemi Olusola (Lead AI Systems Engineer / Product Manager)  
> **Legal Ground Truth:** **Electoral Act 2026** (signed 18 Feb 2026) & INEC Regulations 28 & 29 (empowered by Section 46)  
> **Accompanying Document:** [`docs/VoterVoice_Naija_Accessibility_UIUX_Specification.pdf`](file:///home/gamp/Music/votervoice-naija/docs/VoterVoice_Naija_Accessibility_UIUX_Specification.pdf)

---

## 1. Accessibility Philosophy: "Design for the Edge Cases First"

In Nigerian elections, conventional civic tech platforms systematically disenfranchise millions because they presuppose high-speed 4G/5G mobile internet, costly smartphones, and literacy in formal legal English.

Our UI/UX architecture operates on the principle of **Universal Inclusive Design**:  
*When an interface is engineered for a deaf voter at a noisy rural polling station, an illiterate market trader in Warri, and a visually impaired farmer on a 2G keypad phone, the mainstream experience for every Nigerian voter becomes frictionless, intuitive, and dignified.*

```
                   +-------------------------------------------------------+
                   |            VOTERVOICE NAIJA DUAL INTERFACE            |
                   +-------------------------------------------------------+
                                   |                       |
                [A. PHYSICAL 2G GSM INTERFACE]   [B. NEXT.JS BROWSER SIMULATOR]
                - Telecom USSD (*384*24#)         - Interactive Nokia 2G Phone
                - Toll-Free IVR Voice (0800)      - Digital Form EC30PWD Modal
                - Keypad DTMF Tone Navigation     - WCAG 2.1 AA High-Contrast Mode
                - Pre-Rendered Native Audio       - Keyboard & Screen Reader ARIA
```

---

## 2. The 4 Systemic Pillars of Inclusive UX

Every single design choice in VoterVoice Naija maps directly to solving one of Nigeria's systemic barriers:

1. **Zero-Data Hardware Inclusivity:**  
   Over 40% of voting-age adults in rural and semi-urban communities own basic 2G feature phones ("Yam phones" e.g., Nokia 105, Tecno T301). Our USSD menu (`*384*24#`) operates across pure GSM signaling channels—requiring **zero mobile data** and **zero smartphone ownership**. Responses are strictly tuned to **under 160 characters** to prevent GSM packet fragmentation.
2. **Native Oral & Dialectal Fluency:**  
   Nigeria's oral culture thrives in local markets and community radio. VoterVoice replaces English legal text with **conversational native audio** in Hausa, Yoruba, Igbo, and Pidgin via toll-free voice (`0800-VOTE-NG`) with keypad DTMF fallback.
3. **Visual-First Cognitive Design:**  
   Millions of eligible voters cannot read formal text. We implement **Digital Form EC30PWD**—an interactive 5-step visual voting sequence with high-contrast pictograms illustrating accreditation, ballot secrecy, and inward vertical folding.
4. **Assistive Autonomy for PWDs:**  
   Over 25 million Nigerians live with disabilities. We provide spatial audio layout rehearsal for visually impaired voters (complementing INEC's Form EC30E Braille guides) and educate on the statutory right to voter-chosen escorts (**Electoral Act 2026, Section 54**).

---

## 3. Real-World Beneficiary Personas

- **Amina (Student, Oyo State):**  
  *21yo deaf voter • Budget smartphone • Zero mobile data*  
  Needs high-contrast visual guides (Form EC30PWD) with zero audio dependency; learns how to assert priority queue access under Electoral Act 2026 Section 54 without needing sign-language interpreters on site.
- **Mallam Musa (Farmer, Rural Sokoto):**  
  *54yo • 2G Yam Phone (Nokia 105) • Hausa language only*  
  Keypad USSD dialer with fast timeout recovery; needs unambiguous legal guidance on BVAS facial capture under Section 47 when manual farm work wears down finger friction ridges.
- **Mama Blessing (Trader, Warri Market):**  
  *42yo • Basic phone • Non-literate in English • Pidgin speaker*  
  Toll-free voice call (`0800`) with warm, natural human audio; learns the "inward vertical fold" rule to ensure wet indelible thumbprint ink does not smudge into an opposing party box.

---

## 4. Key UI/UX Features & Assistive Suite Specifications

### Feature 1: Interactive 2G Nokia Phone Simulator (`PhoneSimulator.tsx`)
- **Judge Accessibility:** International judges evaluating the hackathon cannot dial Nigerian GSM shortcodes. The simulator replicates a physical Nokia feature phone directly in desktop/mobile browsers.
- **Skeuomorphic Retro LCD:** High-contrast monochrome green LCD screen (`#C7E0B8`) displaying authentic multi-line USSD menus with cursor blinking and 160-character budget counters.
- **Tactile Audio Synthesis:** Built-in Web Audio API sound generator produces authentic dual-tone multi-frequency (DTMF) dial tones upon keypresses, replicating physical keypad feedback for low-vision users.
- **Hardware Keyboard Trapping:** Supports physical computer numpad navigation (`0–9`, `*`, `#`, `Enter` to Call/Send, `Backspace` to Clear) so users never have to click on-screen buttons with a mouse.
- **Real Backend Integration:** Dials `*384*24#` to trigger live HTTP requests to `POST /api/ussd`, rendering real state transitions in real time.

### Feature 2: Digital Form EC30PWD (Visual Voting Procedure for Deaf Voters)
- **Origin & Grounding:** Modeled strictly on INEC's official EC30PWD written and visual poster deployed at polling units for deaf and non-literate voters across Nigeria.
- **5-Step Standardized Pictographic Sequence:**
  1. **Accreditation:** Present PVC to Presiding Officer; step in front of BVAS for fingerprint and facial capture.
  2. **Stamped Ballot Issuance:** Verify that the ballot paper is stamped, signed, and dated on the reverse side.
  3. **Secret Voting Booth:** Enter voting cubicle alone; guarantee that no candidate agent or escort witnesses your mark.
  4. **Inward Vertical Fold:** Thumbprint inside chosen candidate box with indelible ink; fold paper inwardly and vertically before leaving booth.
  5. **Ballot Box Insertion:** Drop folded ballot into matching color-coded box; proceed to waiting area to witness public counting.
- **Cognitive UX:** Uses clean SVG iconography with bilingual Pidgin and English labels, eliminating reading fatigue.

### Feature 3: Audio Ballot Navigation & Escort Protections (For Blind Voters)
- **Spatial Layout Rehearsal:** Pre-recorded spoken audio guide explaining the ballot paper spatial structure (number of party rows, symbol placement, thumbprint box positions).
- **Complements Physical Braille Guide:** INEC provides physical Form EC30E Braille jackets at polling units. Our audio guide serves as pre-election rehearsal so blind voters arrive with mental clarity.
- **Escort Rights Education (Section 54(2)):** Replaces vague third-party warnings with clear statutory text: *Voters with visual impairment or severe disability have the inviolable legal right to be assisted by an escort of their own choosing, without official interference.*

### Feature 4: WCAG 2.1 AA Compliance Standards
- **High-Contrast Mode (>= 7:1 Contrast Ratio):** Exceeds standard AA level (4.5:1) to satisfy AAA requirements for text legibility, offering an instant dark mode toggle (`#0F172A` background with `#F8FAFC` text and `#008751` emerald accents).
- **Minimum Touch Target Size:** All interactive buttons and phone dialer keys strictly satisfy the **48px &times; 48px** minimum touch area, preventing mis-taps by elderly voters or users with tremors.
- **Screen Reader Semantic ARIA Landmarks:** The phone simulator uses `aria-live="polite"` on the LCD display; dialogs use `role="dialog"` and `aria-modal="true"` with trapped focus.
- **Zero-Motion / Reduced Motion:** Full compliance with `prefers-reduced-motion` media query, disabling pulse animations.

---

## 5. The 4 Complete User Journey Maps

### Journey 1: Amina (Deaf & Non-Literate First-Time Voter) — Visual-First Journey
- **Touchpoint:** Next.js Web Simulator / Community Civic Kiosk | **Channel:** Digital Form EC30PWD
- **Stage 1 (Discovery):** Opens VoterVoice; sees prominent high-contrast Deaf Accessibility icon (ear with slash).
- **Stage 2 (Visual Rehearsal):** Clicks Form EC30PWD modal; steps through 5 visual cards showing accreditation, secrecy, and folding.
- **Stage 3 (Ballot Secrecy):** Studies the Inward Vertical Fold card to prevent wet indelible ink from smudging into adjacent candidate box.
- **Stage 4 (PU Arrival):** Arrives at PU; shows downloaded EC30PWD card to claim priority queue right under Electoral Act 2026 Section 54(1)–(2).
- **Stage 5 (Open Count):** Stays past 2:30 PM to witness public counting and Form EC8A wall pasting under Section 60(1)–(5).

### Journey 2: Mallam Musa (Rural Sokoto Farmer) — 2G Feature Phone USSD Journey
- **Touchpoint:** Basic 2G "Yam Phone" (Nokia 105) | **Channel:** USSD GSM Signaling (`*384*24#`)
- **Stage 1 (Dial):** Dials `*384*24#`; network session opens instantly with `CON` menu requiring zero mobile data.
- **Stage 2 (Language):** Presses `1` for Hausa; receives localized category menu in conversational phrasing.
- **Stage 3 (Inquiry):** Presses `1` to check BVAS rules when hard farming labor wears down fingerprint friction ridges.
- **Stage 4 (Legal Rule):** Receives `END` text (< 160 chars) explaining statutory right to BVAS facial capture under Section 47.
- **Stage 5 (Election Day):** Confidently insists on facial capture at his rural PU, ensuring his vote is legally accredited.

### Journey 3: Mama Blessing (Warri Market Trader) — Toll-Free IVR Voice Call Journey
- **Touchpoint:** Basic Mobile Phone | **Channel:** Inbound Voice Call (`0800-VOTE-NG` via Africa's Talking)
- **Stage 1 (Call):** Dials toll-free `0800-VOTE-NG`; telecom reverse-billing ensures caller airtime remains ₦0.00.
- **Stage 2 (Language):** Hears multilingual prompt; presses `4` on keypad for Nigerian Pidgin.
- **Stage 3 (Spoken Query):** Asks: *"Wetin time voting dey close? I dey market."* Backend matches FAQ-006 (confidence 0.73).
- **Stage 4 (Spoken Answer):** Hears pre-rendered native audio: *"Queue dey close 2:30 PM. But if you dey line by 2:30 PM, you MUST vote by law (INEC Reg 28)."*
- **Stage 5 (Protection):** Joins voting line by 2:15 PM and successfully votes, citing official INEC regulations to queue marshals.

### Journey 4: Hackathon Judge / Evaluator — Interactive Simulator Evaluation Journey
- **Touchpoint:** Chrome / Safari Browser | **Channel:** Next.js 14 App Router + Tailwind CSS
- **Stage 1 (First Impression, 0–15s):** Lands on page; observes Nigerian emerald branding and central Nokia 2G Phone Simulator.
- **Stage 2 (Accessibility Inspection, 15–30s):** Toggles High-Contrast mode; tests physical keyboard numpad trapping.
- **Stage 3 (USSD Dialing, 30–70s):** Clicks/dials `*384*24#`; green LCD updates with live `CON` session from FastAPI backend.
- **Stage 4 (Voice IVR, 70–90s):** Dials `0800`; listens to pre-rendered native Pidgin and Hausa audio streams.
- **Stage 5 (Audit Sign-Off, 90–120s):** Reviews Digital Form EC30PWD modal and verifies Electoral Act 2026 citations.

---

## 6. Frontend Architecture & Sprint Deliverables for Martha

### Component Tree (`frontend/src/`)
```
app/page.tsx                    --> Main split-screen container & header
  ├── components/PhoneSimulator.tsx      --> Nokia chassis, LCD screen, Web Audio DTMF synthesis
  ├── components/FormEC30PWDModal.tsx    --> 5-step visual voting procedure modal
  ├── components/AudioRehearsalPlayer.tsx --> Ballot spatial layout guide for visually impaired voters
  ├── components/HighContrastToggle.tsx   --> WCAG AAA (>= 7:1) contrast switch
  └── components/StatutoryGroundingCard.tsx --> Electoral Act 2026 accordion
```

### Martha's Sprint Checklist (Target: Mon Nov 30, 9:00 AM WAT)
- [ ] **Task 1: Wire Live USSD API:** Connect `PhoneSimulator.tsx` to `fetch('http://localhost:8000/api/ussd')`.
- [ ] **Task 2: Build FormEC30PWDModal:** Implement accessible modal with 5 illustrated SVG cards and Pidgin/English labels.
- [ ] **Task 3: High-Contrast Theme Switch:** Implement global CSS high-contrast toggle ensuring text meets >= 7:1 ratio (WCAG AAA).
- [ ] **Task 4: Physical Keypad Listeners:** Add `window.addEventListener('keydown')` trapping NumPad 0–9, *, #, Enter, and Backspace.
- [ ] **Task 5: Screen Reader ARIA Audit:** Verify `aria-live="polite"` updates on the simulator LCD screen and `aria-modal` on PWD guide.
