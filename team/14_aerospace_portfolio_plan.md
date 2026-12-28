# Turning GitHub & YouTube/TikTok Builds into an Aerospace Portfolio

A concise playbook for converting public engineering builds into aerospace internships, scholarships, and graduate school admissions—while staying clean on IP and export-control rules once hired.

---

## 1. Position Every Build for Three Audiences

Use a **two-layer publishing loop**: the YouTube/TikTok video is the hook (visual demo, story, and clarity), while the linked GitHub repo is the engineering proof (requirements, trade studies, CAD/code, and test data).

- **Aerospace Internships:** Hiring managers care about engineering rigor—clear requirements, version control, debugging, safety margins, and measurable specs (mass, power, latency, cost, reliability).
- **Scholarships:** Committees reward initiative, self-funded resourcefulness, and STEM outreach impact (open-source documentation, tutorials, audience reach, and helping other students build).
- **Grad School (MS / Research Path):** Faculty look for modeling vs. measured test data, error/uncertainty analysis, reproducible code/datasets, literature context, and clear next research questions.

**Portfolio Hygiene:** Pin your top 4–6 repos on GitHub, include a 1-page personal portfolio site or PDF project sheet linked at the top of your resume, and link the matching GitHub repo in every video description.

---

## 2. Clean GitHub Repo README Template

Copy this structure into every project repo so a recruiter or professor can evaluate your engineering depth in under 60 seconds:

```markdown
# <Project Name>

One-sentence summary of what the system does and the core constraint it solves.

**Demo Video:** [Watch on YouTube](https://youtube.com/...) | **Status:** Prototype / Validated

![System Demo or Architecture](docs/demo.gif)

## 1. Problem & Requirements
- **Goal:** What problem does this solve?
- **Key Requirements:**
  - Mass / Size: `<e.g., < 450 g>`
  - Power / Latency / Accuracy: `<e.g., < 150 ms response time, 5V USB-C>`
  - Budget: `<e.g., < $85 BOM>`

## 2. System Architecture
- **Hardware:** Microcontroller/SBC, sensors, actuators, structural parts (CAD in `/cad`).
- **Software:** Language, frameworks, control logic, telemetry (`/src`).
- Include a clean block diagram (`docs/architecture.png` or Mermaid diagram).

## 3. Design Decisions & Tradeoffs
| Subsystem | Options Considered | Chosen Option | Rationale |
|---|---|---|---|
| Actuator | Servo vs. Stepper | Stepper | Higher holding torque at lower cost |

## 4. Testing, Validation & Failure Analysis
- **Predicted vs. Measured:** Compare calculations/simulation against bench or flight tests.
- **Failures & Fixes:** Document 1–2 real bugs or hardware failures and how you diagnosed and fixed them (engineers love honest post-mortems).

## 5. Bill of Materials (BOM) & How to Reproduce
- Link to `docs/bom.csv` with part numbers, quantities, and unit costs.
- Exact steps to flash firmware, run simulations, or 3D-print/assemble.

## 6. Next Steps & License
- Known limitations and planned v2 improvements.
- License (e.g., MIT for code, CERN-OHL for hardware).
```

---

## 3. Aerospace Resume Bullet Formula

Use the **STAR-Spec formula** to turn any build or video into a recruiter-ready bullet:

> **[Strong Action Verb] + [System/Component Built or Analyzed] + [Tools/Methods Used] + [Quantified Engineering Result]**

### Strong Examples
- **Hardware / Mechatronics Build:** *Designed and prototyped an automated door-actuation system using ESP32, C++, and SolidWorks, reducing actuation latency to 140 ms across 200+ bench test cycles at a $68 BOM cost.*
- **Simulation / Aerospace Analysis:** *Modeled 6-DOF rocket trajectory and apogee sensitivity in Python/MATLAB, validating simulated drag coefficients within 4.2% of onboard barometric flight telemetry.*
- **Content / STEM Outreach (Scholarships & Leadership):** *Published open-source hardware documentation and engineering build breakdowns on YouTube/GitHub (X views, Y stars), enabling students to reproduce low-cost mechatronics builds.*

### Quick Rules
- Lead with **engineering specs**, not video vanity metrics (put views/subscribers under a brief "STEM Outreach" or "Projects" note unless applying for a scholarship/fellowship).
- Avoid vague verbs (*"Worked on," "Helped with"*); use *"Designed," "Simulated," "Fabricated," "Validated," "Debugged," "Reduced."*
- Keep each project to 2–3 bullets max and hyperlink the project title to its GitHub repo or demo.

---

## 4. Employer IP, Moonlighting & ITAR/EAR Separation Rules

Once you accept an aerospace internship, co-op, or full-time role (especially at defense/space primes or startups), strict separation protects both your career and your personal channel.

1. **Strict Resource Separation (Zero Overlap):**
   - Never use employer laptops, phones, CAD/MATLAB licenses, 3D printers, lab equipment, parts, GitHub Enterprise accounts, or paid work hours for personal builds or videos.
   - Keep personal repos, email, cloud storage, and video editing strictly on personal hardware and personal networks.
2. **Disclose Prior Inventions Up Front:**
   - During onboarding, list your existing GitHub repos, YouTube/TikTok channels, and ongoing personal projects on the **Prior Inventions / Excluded Inventions** schedule of your Invention Assignment Agreement.
   - Maintain timestamped Git commit histories proving pre-employment creation.
3. **Check Moonlighting & Outside-Activity Policies:**
   - Review your offer letter and employee handbook for outside-business or monetization clauses.
   - If your channel generates revenue (AdSense, sponsorships, affiliate links) or covers topics close to your employer's business, request written HR/Legal clearance before posting or monetizing.
4. **ITAR / EAR & Export-Control Compliance (Critical in Aerospace):**
   - Never publish controlled technical data under **ITAR** (defense articles, certain propulsion, guidance/navigation/control, or launch-vehicle specs) or **EAR** (dual-use controlled tech).
   - Stick strictly to publicly available, hobbyist, or fundamental-research concepts—never reverse-engineer or share proprietary designs, test data, tolerances, or manufacturing processes from work.
   - Never film inside an employer facility, lab, or badge-controlled area, and never show whiteboards, screens, badges, or customer hardware in background footage.
5. **Social Media & Branding Hygiene:**
   - Keep your channel clearly personal (e.g., *"Personal projects and views are my own, not my employer's"*).
   - Check company communications policy before mentioning your employer's name or job title in videos.
