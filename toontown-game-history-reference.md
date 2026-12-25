# Toontown Online: background reference for a modernization project

Researched 25 December 2026. This covers the world outside the source code: history, design, successors, technology, licensing, and modernization work that has shipped.

**How to read the sourcing**

- Links sit next to the claims they support. All linked pages were opened during this research unless marked otherwise.
- **[Conflict]** means sources disagree. **[Unconfirmed]** means I saw the claim only in a search snippet, or could not open the source. **[Inference]** is my own reading.
- Most release dates come from community wikis that archive the original patch notes. They are good sources, but not Disney's own pages.
- Most pages were read through an automated page reader that summarizes. Check exact numbers at the link before relying on them.

---

## 1. Timeline

### Development and launch

| Date | Event | Source |
|---|---|---|
| 1998 | Disney's VR Studio starts a multiplayer project to test the mass-market idea | [ACM paper by the developers, 2003](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf) |
| About 6 months in | The team drops its first scripting language and moves to Python | [Goslin postmortem, 2004](https://www.gamedeveloper.com/business/postmortem-disney-online-s-toontown) |
| 2001 to 16 Jan 2002 | Beta 1 | [Wikipedia](https://en.wikipedia.org/wiki/Toontown_Online) |
| 10 Sep to 21 Oct 2002 | Beta 2, adding Toon HQ, gag shops, clothing stores, jumping and Cog health meters | [2002 notes](https://toontown.wiki.gg/wiki/Release_notes_(2002)) |
| 21 Oct 2002 | Paid "Sneak Preview" begins | [2002 notes](https://toontown.wiki.gg/wiki/Release_notes_(2002)) |
| 2 Jun 2003 | Public launch | [2003 notes](https://toontown.wiki.gg/wiki/Release_notes_(2003)) |

### Major content updates (live servers)

| Date | Update | Source |
|---|---|---|
| 20 Mar 2003 | Cog invasions | [2003 notes](https://toontown.wiki.gg/wiki/Release_notes_(2003)) |
| 20 May to 26 Aug 2003 | Estates arrive in stages: early housing, then estate fishing, then decoration through Clarabelle's Cattlelog | [2003 notes](https://toontown.wiki.gg/wiki/Release_notes_(2003)) |
| 14 Nov 2003 | Rebuilt fishing: 50 species, better rods, trophies | [2003 notes](https://toontown.wiki.gg/wiki/Release_notes_(2003)) |
| 19 Dec 2003 | **Sellbot HQ**, the first Cog HQ, with the Factory, disguises, Skelecogs and Goons | [2003 notes](https://toontown.wiki.gg/wiki/Release_notes_(2003)) |
| 3 Sep 2004 | Doodles (pets) and pet shops | [2004 notes](https://toontown.wiki.gg/wiki/Release_notes_(2004)) |
| 17 Feb 2005 | **Cashbot HQ** | [2005 notes](https://toontown.wiki.gg/wiki/Release_notes_(2005)) |
| 15 Sep 2005 | **Goofy Speedway** (kart racing) | [2005 notes](https://toontown.wiki.gg/wiki/Release_notes_(2005)) |
| 25 or 26 Apr 2006 | **Lawbot HQ**. **[Conflict]** on the day | [25th](https://toontown.wiki.gg/wiki/Release_notes_(2006)), [26th](https://toontown.wiki.gg/wiki/Toontown_Online_Timeline) |
| 14 Sep 2006 | **Gardening** | [2006 notes](https://toontown.wiki.gg/wiki/Release_notes_(2006)) |
| 25 Oct 2006 | Level 7 gags | [2006 notes](https://toontown.wiki.gg/wiki/Release_notes_(2006)) |
| 28 Nov 2006 | Mac OS X version | [Wikipedia](https://en.wikipedia.org/wiki/Toontown_Online) |
| 12 Sep 2007 | **MiniGolf** at Chip 'n Dale's Acorn Acres | [2007 notes](https://toontown.wiki.gg/wiki/Release_notes_(2007)) |
| 6 Mar 2008 | **Bossbot HQ** and the C.E.O. | [2008 notes](https://toontown.wiki.gg/wiki/Release_notes_(2008)) |
| 19 Dec 2008 | SpeedChat Plus (filtered typed chat) | [2008 notes](https://toontown.wiki.gg/wiki/Release_notes_(2008)) |
| 17 Mar 2009 | Boarding Groups | [2009 notes](https://toontown.wiki.gg/wiki/Release_notes_(2009)) |
| 26 Mar 2009 | **Toon Parties**, up to 20 Toons | [2009 notes](https://toontown.wiki.gg/wiki/Release_notes_(2009)) |
| 14 May 2010 | Silly Meter at Toon Hall, with Silly Surges in Cog battles | [2010 notes](https://toontown.wiki.gg/wiki/Release_notes_(2010)) |
| 17 Feb 2011 | **Sellbot Field Offices**, the only department to get them | [2011 notes](https://toontown.wiki.gg/wiki/Release_notes_(2011)), [wiki page](https://toontown.wiki.gg/wiki/Field_office) |
| 14 Jul 2011 | Accessories (hats, glasses, backpacks, shoes) | [2011 notes](https://toontown.wiki.gg/wiki/Release_notes_(2011)) |
| 2012 | Mostly maintenance and stability; no major content | [2012 notes](https://toontown.wiki.gg/wiki/Release_notes_(2012)) |
| 18 Jan 2013 | Street M.A.P.S., showing task locations and Cog density | [2013 notes](https://toontown.wiki.gg/wiki/Release_notes_(2013)) |
| 11 Apr 2013 | Faster Toon running speed | [2013 notes](https://toontown.wiki.gg/wiki/Release_notes_(2013)) |
| 11 Jul 2013 | Faster battle reward screens with a Skip button | [2013 notes](https://toontown.wiki.gg/wiki/Release_notes_(2013)) |

The HQ pages do not give separate release dates for the V.P., C.F.O. or C.J. fights, so use the HQ dates ([V.P.](https://toontown.wiki.gg/wiki/Vice_President), [C.F.O.](https://toontown.wiki.gg/wiki/Chief_Financial_Officer), [C.J.](https://toontown.wiki.gg/wiki/Chief_Justice)).

### Closure

- Disney announced the closure on 20 August 2013. All players got member features free, and billing stopped the same day ([closure page](https://toontown.wiki.gg/wiki/Closure_of_Toontown_Online)).
- Servers closed on 19 September 2013 ([closure page](https://toontown.wiki.gg/wiki/Closure_of_Toontown_Online)).
- Disney's stated reason was a move toward other online and mobile games. Jesse Schell later pointed to free-to-play mobile games undercutting desktop subscriptions ([closure page](https://toontown.wiki.gg/wiki/Closure_of_Toontown_Online)).

---

## 2. How the game was meant to play

### Design intent, from the people who built it

The best single source is the 2003 ACM paper by Mine, Shochet and Hughston ([PDF](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)). Its main points:

- **An interlocking loop.** Time was meant to split roughly evenly between battles, minigames and social play. Minigames earn jellybeans, jellybeans buy gags, gags defeat Cogs, and the playground heals you ([paper, 2.3](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **Grouping without talking.** You join a battle by walking into it, and a minigame by boarding the trolley ([paper, 2.3](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **No kill stealing.** Rewards follow each player's contribution, and Cogs tend to target stronger Toons, which shields new players ([paper, 2.3](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **Soft failure.** A defeated Toon goes sad and returns to the playground, with no permanent damage ([paper, 2.4](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **Little to grief with.** There is no player combat, trading or stealing ([paper, 2.4 and 2.5](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **Safe chat.** SpeedChat uses fixed phrases. Open chat needed a code swapped outside the game ([paper, 2.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **Simple controls and short sessions.** Arrow keys only, few hotkeys, and activities that take minutes ([paper, 2.5](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **A polished start.** The team put heavy work into the first 30 minutes ([postmortem](https://www.gamedeveloper.com/business/postmortem-disney-online-s-toontown)).

### Laff (health and overall progress)

Toons start at 15 Laff and can reach 137 ([Laff points](https://toontown.wiki.gg/wiki/Laff_points)). All figures below come from that page:

| Source of Laff | Gain | Running total | Reference |
|---|---|---|---|
| Playground ToonTasks | +85 | 100 | [Laff points](https://toontown.wiki.gg/wiki/Laff_points) |
| Fishing | +7 | 107 | [Laff points](https://toontown.wiki.gg/wiki/Laff_points) |
| Gardening | +4 | 111 | [Laff points](https://toontown.wiki.gg/wiki/Laff_points) |
| Racing | +3 | 114 | [Laff points](https://toontown.wiki.gg/wiki/Laff_points) |
| Golf | +3 | 117 | [Laff points](https://toontown.wiki.gg/wiki/Laff_points) |
| Four maxed Cog disguises | +5 each | 137 | [Laff points](https://toontown.wiki.gg/wiki/Laff_points) |

### Gags

- There are seven tracks of seven gags: Toon-Up, Trap, Lure, Sound, Throw, Squirt and Drop. That is also the order they fire in battle ([Gags](https://toontown.wiki.gg/wiki/Gags)).
- Everyone starts with Throw and Squirt. A Toon can hold only six tracks, so each player gives one up ([Gags](https://toontown.wiki.gg/wiki/Gags)).
- A new track takes 16 animation frames, earned through ToonTasks ([Gags](https://toontown.wiki.gg/wiki/Gags)).
- Using a gag earns skill, but not against a Cog of lower level than the gag. Invasions and buildings multiply the skill earned ([Gags](https://toontown.wiki.gg/wiki/Gags)).
- Level 7 gags unlock at 10,000 skill. Gags grown in a garden are stronger ([Gags](https://toontown.wiki.gg/wiki/Gags)).

### ToonTasks by playground

| Playground | Laff cap | Gag track training | Gag pouch | Bean jar | Source |
|---|---|---|---|---|---|
| Toontown Central | 25 | Toon-Up or Sound | 25 | 50 | [guide](https://toontown.wiki.gg/wiki/ToonTask_Guide/Toontown_Central) |
| Donald's Dock | 34 | Lure or Drop | not listed | 60 | [guide](https://toontown.wiki.gg/wiki/ToonTask_Guide/Donald%27s_Dock) |
| Daisy Gardens | 43 | none ([Gags](https://toontown.wiki.gg/wiki/Gags)) | 35 | 80 | [guide](https://toontown.wiki.gg/wiki/ToonTask_Guide/Daisy_Gardens) |
| Minnie's Melodyland | 52 | Trap, or whichever of Toon-Up/Sound was skipped | not listed | 100 | [guide](https://toontown.wiki.gg/wiki/ToonTask_Guide/Minnie%27s_Melodyland) |
| The Brrrgh | 61 | the two tracks still missing | not listed | 120 | [guide](https://toontown.wiki.gg/wiki/ToonTask_Guide/The_Brrrgh) |
| Donald's Dreamland | 71, 81, then 100 | none; awards Cashbot suit parts | 60, 70, 80 | 150, 200, 250 | [guide](https://toontown.wiki.gg/wiki/ToonTask_Guide/Donald%27s_Dreamland) |

- Each playground's tasks also unlock teleport access. Toons grow from one task slot to four ([ToonTask page](https://toontown.wiki.gg/wiki/Toontask)).
- Dreamland alone gives 39 Laff, against 9 or 10 in each earlier area, so progress slows sharply there ([Laff points](https://toontown.wiki.gg/wiki/Laff_points)). **[Inference]** This is a natural place to look when tuning pace.
- The missing pouch values are blank on the wiki. The game source should settle them.

### Cogs, headquarters and bosses

There are four departments with eight regular Cogs each. Cogs also take over buildings of up to five floors and launch invasions ([Cogs](https://toontown.wiki.gg/wiki/Cogs)).

| Department | Facility | Boss and how you win | Source |
|---|---|---|---|
| Sellbot | Factory, which gives one suit part per run | **V.P.** Beat Cogs, then Skelecogs, then knock him off the ledge with pies. Reward: a rescued SOS Toon | [HQ](https://toontown.wiki.gg/wiki/Sellbot_Headquarters), [V.P.](https://toontown.wiki.gg/wiki/Vice_President) |
| Cashbot | Three Mints; the larger two need 66 and 71 Laff | **C.F.O.** Beat Cogs, then disable the Goons he sends out and throw safes at him. Reward: Unite phrases | [HQ](https://toontown.wiki.gg/wiki/Cashbot_Headquarters), [C.F.O.](https://toontown.wiki.gg/wiki/Chief_Financial_Officer) |
| Lawbot | Four District Attorney's Offices; the later three need 81, 86 and 96 Laff | **C.J.** Tip the evidence scale toward the Toons. Includes a jury cannon round | [HQ](https://toontown.wiki.gg/wiki/Lawbot_Headquarters), [C.J.](https://toontown.wiki.gg/wiki/Chief_Justice) |
| Bossbot | Three Cog golf courses; the larger two need 101 and 106 Laff | **C.E.O.** The longest fight: Cogs, a banquet serving round, more Cogs, then the C.E.O. himself. Reward: pink slips | [HQ](https://toontown.wiki.gg/wiki/Bossbot_Headquarters), [C.E.O.](https://toontown.wiki.gg/wiki/Chief_Executive_Officer) |

- Entering a boss fight needs a complete Cog disguise plus enough of that department's promotion currency (for example [Sellbot](https://toontown.wiki.gg/wiki/Sellbot_Headquarters) and [Cashbot](https://toontown.wiki.gg/wiki/Cashbot_Headquarters)).
- Boss battles hold up to 8 Toons ([postmortem](https://www.gamedeveloper.com/business/postmortem-disney-online-s-toontown)).

### What people praised and criticized

My evidence here is mostly professional reviews. I did not find a survey or a strong fan-written source, so treat "what fans remember most" as thinly supported.

**Praised**

- Cartoon combat with time to think, no real death, and strong chat safety ([Engadget, 2010](https://www.engadget.com/2010/04/16/mmo-family-a-parents-look-at-toontown-online/)).
- Cooperation, good tutorials and frequent new content ([Common Sense Media](https://www.commonsensemedia.org/game-reviews/toontown-online)).
- Minigames, fishing and racing as breaks from fighting ([Worthplaying, 2005](https://www.worthplaying.com/article/2005/11/8/reviews/28831-pc-review-toontown-online/)).
- The anti-corporate joke. Schell describes the theme as resisting being ground down by the corporation ([Wikipedia, Toontown Rewritten](https://en.wikipedia.org/wiki/Toontown_Rewritten)).

**Criticized**

- Repetitive tasks, dated graphics even in 2005, monotonous audio, and lag in kart racing ([Worthplaying, 2005](https://www.worthplaying.com/article/2005/11/8/reviews/28831-pc-review-toontown-online/)).
- The $9.95 monthly price and tight free tier ([Engadget, 2010](https://www.engadget.com/2010/04/16/mmo-family-a-parents-look-at-toontown-online/)).
- Rude or absent strangers, despite the safe chat ([Common Sense Media](https://www.commonsensemedia.org/game-reviews/toontown-online)).

Overall scores were good: 81% on Metacritic and 82% on GameRankings ([Wikipedia](https://en.wikipedia.org/wiki/Toontown_Online)).

---

## 3. Successors

| Project | Status in December 2026 | Source |
|---|---|---|
| Toontown Rewritten | Live. Latest listed version is v4.4.6, 15 Dec 2026 | [2026 notes](https://toontownrewritten.wiki/Release_notes_(2026)) |
| Corporate Clash | Live. Latest listed version is v1.12.3, 14 Dec 2026 | [2026 changelog](https://corporateclash.wiki.gg/wiki/Changelogs_(2026)) |
| Toontown Offline | Closed beta, no public download | [official site](https://www.toontownoffline.com/) |
| Open Toontown | Active source project, updated 24 Dec 2026 | [GitHub organization](https://github.com/open-toontown) |
| Toontown Realms | Offline sandbox plus community servers. I did not confirm how active development is | [Discord listing](https://discord.com/servers/toontown-realms-201520933989646347) |
| Toontown School House | Teaching project, marked inactive | [GitHub](https://github.com/Toontown-Open-Source-Initiative/Toontown-School-House) |
| Project Altis | Old Python 2.7 source, for study only. Its README warns of vulnerabilities and points people to School House | [README](https://github.com/OSToontown/Project-Altis/blob/master/README.md) |

### Toontown Rewritten (TTR)

- Closed alpha opened on 28 October 2013 and full release came on 1 September 2017. It had over 2 million registered users as of 2024 ([Wikipedia](https://en.wikipedia.org/wiki/Toontown_Rewritten)).
- **[Conflict]** One article says work began after the closure was announced ([TTR article](https://en.wikipedia.org/wiki/Toontown_Rewritten)). Another says TTR was created within a week after the shutdown ([Toontown Online article](https://en.wikipedia.org/wiki/Toontown_Online)).

| Date | Technical or visual change | Source |
|---|---|---|
| Jul to Sep 2018 | Toons, then Cogs, moved to a new rig and animation system | [2018 notes](https://toontownrewritten.wiki/Release_notes_(2018)) |
| 29 Nov 2018 | Options menu, WASD, full key rebinding, walk/run transitions, animation blending, borderless fullscreen | [2018 notes](https://toontownrewritten.wiki/Release_notes_(2018)) |
| 6 Apr 2019 | Panda3D 1.10, with faster loading | [2019 notes](https://toontownrewritten.wiki/Release_notes_(2019)) |
| 2 May 2019 | 125 FPS cap removed | [2019 notes](https://toontownrewritten.wiki/Release_notes_(2019)) |
| 17 Apr 2021 | Animation smoothing on by default | [2021 notes](https://toontownrewritten.wiki/Release_notes_(2021)) |
| 9 Nov 2021 | Python 2 to Python 3, plus a newer Panda3D | [2021 notes](https://toontownrewritten.wiki/Release_notes_(2021)) |
| 30 Nov 2021 | 64-bit Windows client | [2021 notes](https://toontownrewritten.wiki/Release_notes_(2021)) |
| 24 Jul 2022 | Experimental controller and Steam Deck support, anisotropic filtering, mipmapping | [2022 notes](https://toontownrewritten.wiki/Release_notes_(2022)) |
| 24 Aug 2023 | Universal Mac app with Retina and up to 120 FPS | [2023 notes](https://toontownrewritten.wiki/Release_notes_(2023)) |
| 4 Mar 2025 | 32-bit Windows support dropped | [2025 notes](https://toontownrewritten.wiki/Release_notes_(2025)) |
| 25 Apr 2025 | ToonTask backend rebuilt, with 15+ new objective types | [2025 notes](https://toontownrewritten.wiki/Release_notes_(2025)) |

Gameplay changes include:

- Its own Sellbot Field Offices, a redesigned battle menu and friends list access during battle, December 2021 ([2021 notes](https://toontownrewritten.wiki/Release_notes_(2021))).
- A gag rebalance and visible Cog health bars, May 2024 ([2024 notes](https://toontownrewritten.wiki/Release_notes_(2024))).
- 50+ new Lawbot and Bossbot tasks and opt-in alternate tasks, June 2026 ([2026 notes](https://toontownrewritten.wiki/Release_notes_(2026))).

**Toontown Remastered** is TTR's visual overhaul. It replaced a cancelled project called Toontown Retextured and ships one area at a time ([Remastered page](https://toontownrewritten.wiki/Toontown_Remastered)). Dreamland and Cashbot HQ came in September 2024 and The Brrrgh in August 2025 ([same page](https://toontownrewritten.wiki/Toontown_Remastered)). Lawbot and Bossbot HQ followed in June 2026 ([2026 notes](https://toontownrewritten.wiki/Release_notes_(2026))).

**Beware joke patch notes.** TTR's 1 April entries read as real ones. They include a 2019 "downgrade" to a 2002 engine ([2019 notes](https://toontownrewritten.wiki/Release_notes_(2019))) and a 2025 removal of the Trap track ([2025 notes](https://toontownrewritten.wiki/Release_notes_(2025))).

### Corporate Clash

**[Inference]** Of the projects covered here, this one changes the original design the most. At v1.0.0 it had:

- A fifth Cog department (Boardbots), higher Cog levels, and Executive Cogs ([v1.0.0](https://corporateclash.net/releases/v1.0.0)).
- A new Zap track and eight gags per track ([v1.0.0](https://corporateclash.net/releases/v1.0.0)).
- Toon levels that replace Laff and gag-training task rewards, plus clubs and achievements ([v1.0.0](https://corporateclash.net/releases/v1.0.0)).
- Story instances with cutscenes, and boss difficulty that scales with the group ([v1.0.0](https://corporateclash.net/releases/v1.0.0)).
- No gardening or parties, which were removed ([v1.0.0](https://corporateclash.net/releases/v1.0.0)).

Technical changes:

- **v1.1.0 (2020)** moved client and server to Python 3 and Panda3D 1.11.0, and rewrote the battle system to be modular. It also converted textures to PNG, which broke older content packs ([v1.1.0](https://corporateclash.net/releases/v1.1.0); year from the [2020 changelog](https://corporateclash.wiki.gg/wiki/Changelogs_(2020))).
- **v1.10.0 (18 Oct 2024)** upgraded Panda3D again and changed the build process, with slight speed gains on some machines ([v1.10.0](https://corporateclash.net/releases/v1.10.0)).
- **January 2026 plans:** the new inventory system was unfinished. The HUD revamp and movement/camera work were shelved ([dev blog](https://corporateclash.net/news/article/173)).

**[Unconfirmed]** A 29 June 2018 launch date and descent from Project Altis both appeared only in search snippets. The Altis README says that project is not related to Clash, though many of its ideas carried over ([README](https://github.com/OSToontown/Project-Altis/blob/master/README.md)).

### Toontown Offline

- Solo or co-op play with commands, in-game editors and computer-controlled helper Toons. It runs on Windows and Linux ([about page](https://www.toontownoffline.com/about)).
- The current build is based on v1.0.5.0. It connects players directly where possible and falls back to a relay, so port forwarding is rarely needed ([about page](https://www.toontownoffline.com/about)).
- It is separate from Toontown Realms and not affiliated with it ([about page](https://www.toontownoffline.com/about)).
- News posts jump from May 2020 to November 2026, so the project appears to have restarted recently ([official site](https://www.toontownoffline.com/)).
- **[Unconfirmed]** A search snippet described an earlier developer post about moving to Python 3. I could not open it.

### Open Toontown

- Based on Disney's final client version, sv1.0.47.38 ([GitHub](https://github.com/open-toontown/open-toontown)).
- The README asks for the latest Python and a custom Panda3D wheel that includes `libotp` and `libtoontown`. Wheels exist for 64-bit Windows and Apple Silicon Macs ([README](https://raw.githubusercontent.com/open-toontown/open-toontown/develop/README.md)).
- You start four programs in order: OTP server, UberDOG, AI (district), then client ([README](https://raw.githubusercontent.com/open-toontown/open-toontown/develop/README.md)).
- The repository now has an [`otpgo` directory](https://github.com/open-toontown/open-toontown/tree/develop/otpgo). I did not confirm that this is the OtpGo project described in section 4. **[Unconfirmed]** Older forks and guides appear to describe Astron and Python 3.9, so check which version a guide covers.

### Toontown School House (the project being modernized)

- Its code comes from a March 2019 fork of Toontown Offline v1.0.0.0. It needs a customized Astron build of Panda3D ([README](https://raw.githubusercontent.com/Toontown-Open-Source-Initiative/Toontown-School-House/master/README.md)).
- The README does not name a Python version ([README](https://raw.githubusercontent.com/Toontown-Open-Source-Initiative/Toontown-School-House/master/README.md)). The Altis README calls it a Python 3 project ([Altis README](https://github.com/OSToontown/Project-Altis/blob/master/README.md)).
- The [JerryB42 copy](https://github.com/JerryB42/Toontown-School-House) is a fork of that repository.
- See section 5 for its licensing.

---

## 4. Technology

### Panda3D's origin

- It grew from engine work for Disney's Aladdin's Magic Carpet VR ride. Disney released it as open source in 2002, and Carnegie Mellon's Entertainment Technology Center joined development ([Wikipedia](https://en.wikipedia.org/wiki/Panda3D)).
- The team built its own engine because a long-running online game made outside middleware too risky ([paper, section 3](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- Toontown targeted a 300 MHz CPU, 128 MB of RAM and an 8 MB graphics card. It used no real-time shaders ([paper, section 3](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)). **[Inference]** Much of the dated look was a hardware budget, not an engine limit.
- Battle "movies" are built from Intervals, whose state is known at any moment. That lets a late arrival join mid-animation ([paper, 3.5](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)). Keep this property if you touch battle code.

### The OTP server

OTP stands for Online Theme Park ([OtpGo README](https://github.com/LittleToonCat/OtpGo)). The 2003 paper does not use the name in the sections I read, but describes these parts ([paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)):

| Part | Job | Source |
|---|---|---|
| Client Agent | Checks and forwards traffic from players | [paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf) |
| Message Director | Routes messages between server processes | [paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf) |
| State Server | Holds short-term state and tells interested clients | [paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf) |
| AI Server | Runs most game logic, in Python | [paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf) |
| Database Server | Stores persistent data | [paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf) |

- Clients are never trusted; every action is a request ([paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- Messages are defined in a shared Distributed Class (DC) file ([paper, 4.2](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- A district is a copy of the world for up to about 1,000 players. It is just a property of the Toon, so friends can teleport between districts ([paper, 4.3](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).

### Astron and OtpGo

- **Astron** is an open-source server suite inspired by Disney's design, under a BSD 3-Clause license. Its README says **development has been discontinued** and advises against production use ([GitHub](https://github.com/Astron/Astron)).
- **OtpGo** is a newer server in Go, also BSD 3-Clause, that aims to match Disney's original messages. Its documentation and tests are largely unwritten ([GitHub](https://github.com/LittleToonCat/OtpGo)).
- **[Inference]** School House depends on Astron, so the server is a real long-term question. Astron is still reasonable for local testing.

### DNA files

- DNA is Disney's format for describing world layout. A DNA file groups models, textures and game data such as Cog paths ([libpandadna](https://github.com/loblao/libpandadna)).
- This matches the original download plan: ship a kit of reusable parts and assemble streets at runtime ([paper, 4.1](https://www.cp.eng.chula.ac.th/~vishnu/gameResearch/design/toontownJournal.pdf)).
- **OpenLevelEditor** is a modernized version of Disney's editor, under the MIT license. Version 2 has a new interface but is still in heavy development; the `legacy` branch is steadier ([GitHub](https://github.com/OpenToontownTools/OpenLevelEditor)).

### Panda3D today

| Topic | Current state | Source |
|---|---|---|
| Latest release | 1.10.16, 25 Dec 2025 | [download page](https://www.panda3d.org/download/) |
| License | Modified BSD | [GitHub](https://github.com/panda3d/panda3d) |
| Python | 3.4 to 3.14 (and 2.7) | [PyPI](https://pypi.org/project/panda3d/) |
| Platforms | Windows, Linux including ARM64, macOS including Apple Silicon | [PyPI](https://pypi.org/project/panda3d/) |
| Shaders | 1.11 docs describe a new pipeline that converts GLSL 1.50+ for the driver. GLSL 3.30 is advised over the old Cg language | [1.11 docs](https://docs.panda3d.org/1.11/cpp/programming/shaders/known-shader-issues) |
| glTF | Supported through `panda3d-gltf` 1.3.0 | [PyPI](https://pypi.org/project/panda3d-gltf/) |
| Blender | `blend2bam` is the preferred route; the old YABEE exporter is not advised | [1.11 docs](https://docs.panda3d.org/1.11/cpp/pipeline/converting-from-blender) |

**Panda3D 1.11 status.** Documentation for 1.11 exists and Corporate Clash reported using 1.11.0 ([v1.1.0](https://corporateclash.net/releases/v1.1.0)). I found no official 1.11 release: the [releases page](https://www.github.com/panda3d/panda3d/releases) lists nothing past 1.10.16.

**Physically based rendering (PBR) add-ons**

| Add-on | What it offers | Watch for | Source |
|---|---|---|---|
| `panda3d-simplepbr` 0.13.1 | Light, simple PBR with normal maps, basic shadows and tone mapping. BSD, OpenGL 2.1+ | Shadows for directional lights and spotlights only | [GitHub](https://github.com/Moguri/panda3d-simplepbr), [PyPI](https://pypi.org/project/panda3d-simplepbr/) |
| `panda3d-complexpbr` 0.6.8 | Reflections, ambient occlusion, bloom | **PyPI lists its license as proprietary**, and it needs GLSL 4.30 | [PyPI](https://pypi.org/project/panda3d-complexpbr/) |
| RenderPipeline | Deferred rendering, time of day, post effects | Needs OpenGL 4.3. I could not confirm recent activity | [GitHub](https://github.com/tobspr/RenderPipeline) |

---

## 5. Legal and licensing background

This is factual background, not legal advice.

### What the repositories say about themselves

| Project | Code | Assets and origin | Source |
|---|---|---|---|
| Toontown School House | Permissive license from the Toontown Open-Source Initiative (2022). It excludes the `resources` folder | The README says reverse-engineered Toontown code belongs to Disney. It also says Parties and Code Redemption are based on a **leak of Toontown source code** | [LICENSE](https://raw.githubusercontent.com/Toontown-Open-Source-Initiative/Toontown-School-House/master/LICENSE.md), [README](https://raw.githubusercontent.com/Toontown-Open-Source-Initiative/Toontown-School-House/master/README.md) |
| Open Toontown | BSD 3-Clause, in the name of Open Toontown (2019) | The separate assets repository grants no license, says the files remain Disney's, and limits them to reference use | [LICENSE](https://raw.githubusercontent.com/open-toontown/open-toontown/develop/LICENSE), [resources](https://github.com/open-toontown/resources) |

**[Inference]** A license can only cover what its author had the right to license. The permissive files in these projects do not show that Disney agreed to anything. The parts with the cleanest footing are the independently written ones: Panda3D, Astron and OtpGo. OpenLevelEditor is MIT-licensed but [derives from Disney's in-house editor](https://github.com/OpenToontownTools/OpenLevelEditor), so the same question applies to it.

### How Disney has acted

- **Toontown:** Disney has declined to comment on TTR when asked and has done little to stop it ([Wikipedia](https://en.wikipedia.org/wiki/Toontown_Rewritten)). I found no reported takedown of TTR, and no sign of a license or permission.
- Schell, who likes the project, has still said fans are violating copyrights ([Wikipedia](https://en.wikipedia.org/wiki/Toontown_Rewritten)).
- **Club Penguin Rewritten** shows the other outcome. In April 2022 it closed at Disney's request, London police took over the site, and three people were arrested on suspicion of distributing infringing material. TechCrunch noted that the site had earned ad revenue ([TechCrunch](https://techcrunch.com/2022/04/13/club-penguin-rewritten-shut-down-disney/)).

### How the long-running projects limit their risk

- TTR is free, runs no ads, takes no outside donations for server costs, removed Disney characters, and makes visitors confirm it is not affiliated with Disney ([Wikipedia](https://en.wikipedia.org/wiki/Toontown_Rewritten)).
- Corporate Clash is non-profit, takes no donations and states it is not affiliated with Disney ([FAQ](https://corporateclash.net/help/faq)).
- **[Inference]** These choices reduce friction. They do not amount to permission.

### U.S. rules on discontinued games

- A current exemption to the law against bypassing copy protection covers games whose outside server support has ended. It allows individual play, plus preservation by libraries, archives and museums ([Copyright Office form](https://www.copyright.gov/1201/2027/petitions/renewal/Renewal-Pet-Abandoned-Video-Games-Dan-Elkins.pdf)).
- The petition on that form describes "local gameplay" as one machine or locally connected machines, not play through an online service ([same document](https://www.copyright.gov/1201/2027/petitions/renewal/Renewal-Pet-Abandoned-Video-Games-Dan-Elkins.pdf)).
- The Office is reviewing these exemptions now. It plans to renew all but one existing exemption, and the one held back concerns medical devices. Renewed rules would run from October 2027 to October 2030 ([Copyright Office](https://www.copyright.gov/1201/2027/)).
- **[Inference]** The exemption is about bypassing access controls. It does not appear to grant rights to copy, change or distribute Disney's code or art.
- **[Unconfirmed]** I could not retrieve the text of the rule itself, 37 CFR 201.40. I also could not check the current status of the "Toontown" trademarks.

### Practical reading for a hobby project **[Inference]**

- Private, local, non-commercial tinkering is the lowest-exposure use. Hosting publicly, distributing Disney assets, or taking money raises it.
- Before publishing anything, ask a lawyer. Pay particular attention to the parts that School House says came from leaked code.

---

## 6. Modernization ideas

### Shown to work in a Toontown project

| Idea | Evidence | Lesson |
|---|---|---|
| Move to Python 3 | TTR, [Nov 2021](https://toontownrewritten.wiki/Release_notes_(2021)); Clash, [v1.1.0](https://corporateclash.net/releases/v1.1.0) | TTR tested that the game still felt the same afterward |
| Use a current Panda3D | TTR saw better speed and loading, [Apr 2019](https://toontownrewritten.wiki/Release_notes_(2019)); Clash, [v1.10.0](https://corporateclash.net/releases/v1.10.0) | Expect fixes afterward. TTR's Aug 2023 update led to weeks of [engine patches](https://toontownrewritten.wiki/Release_notes_(2023)) |
| Higher frame rates | TTR removed its [125 FPS cap](https://toontownrewritten.wiki/Release_notes_(2019)) and later added a [limit option](https://toontownrewritten.wiki/Release_notes_(2021)) | Look for logic tied to frame rate. TTR fixed [rotation speeds](https://toontownrewritten.wiki/Release_notes_(2019)); Clash fixed [cannon movement](https://corporateclash.wiki.gg/wiki/Changelogs_(2020)) |
| Smooth and blended animation | TTR, [2018](https://toontownrewritten.wiki/Release_notes_(2018)), on by default in [2021](https://toontownrewritten.wiki/Release_notes_(2021)) | Ship it as an option first |
| WASD, rebinding, walk and sprint | TTR, [2018](https://toontownrewritten.wiki/Release_notes_(2018)) and [2021](https://toontownrewritten.wiki/Release_notes_(2021)) | High value, and separate from the art |
| Controller support | TTR, [2022](https://toontownrewritten.wiki/Release_notes_(2022)); menus followed in [2023](https://toontownrewritten.wiki/Release_notes_(2023)) | Menus need their own work |
| In-game options and better window handling | TTR, [2018](https://toontownrewritten.wiki/Release_notes_(2018)); V-Sync in [Clash v1.1.0](https://corporateclash.net/releases/v1.1.0) | Early win for players |
| Sharper fonts, filtering and PNG textures | TTR [fonts](https://toontownrewritten.wiki/Release_notes_(2019)) and [filtering](https://toontownrewritten.wiki/Release_notes_(2022)); Clash [PNG](https://corporateclash.net/releases/v1.1.0) | Changing texture formats breaks existing content packs |
| Remaster one area at a time | TTR's [Remastered](https://toontownrewritten.wiki/Toontown_Remastered) shipped after the earlier full overhaul was cancelled | Small releases finish |
| Clearer battle information | TTR [Cog health bars](https://toontownrewritten.wiki/Release_notes_(2024)); Clash [Cog Gallery](https://corporateclash.net/releases/v1.1.0) | Helps without changing balance |
| Rebuild the battle or task code | Clash [battles](https://corporateclash.net/releases/v1.1.0); TTR [ToonTasks](https://toontownrewritten.wiki/Release_notes_(2025)) | TTR needed several [same-week fixes](https://toontownrewritten.wiki/Release_notes_(2025)), so back up saves and test old ones |
| Accessibility options | TTR visual cues for [sound](https://toontownrewritten.wiki/Release_notes_(2018)), [high-contrast nametags](https://toontownrewritten.wiki/Release_notes_(2021)) and a [colorblind mode](https://toontownrewritten.wiki/Release_notes_(2023)) | Cheap to include from the start |

### Available, but I found no Toontown project confirming it

- **PBR lighting** through the add-ons in section 4. Toontown's art uses plain color textures only ([wiki](https://toontown.wiki.gg/wiki/Panda3D)), so PBR would need new materials, not just a switch. **[Inference]** `simplepbr` is the safest first experiment because of its license and low requirements ([GitHub](https://github.com/Moguri/panda3d-simplepbr)).
- **A Blender and glTF art pipeline** using `blend2bam` ([docs](https://docs.panda3d.org/1.11/cpp/pipeline/converting-from-blender)).

### Approach with care

- **Multithreaded rendering.** Clash called it highly experimental and prone to crashes ([v1.1.0](https://corporateclash.net/releases/v1.1.0)). The older 1.9 manual also calls it experimental, and says it may not help a game already running at 60 FPS ([manual](https://docs.panda3d.org/1.9/cpp/programming/rendering-process/multithreaded-render-pipeline)).
- **Large, tangled redesigns.** Clash shelved its HUD revamp, camera work and taskline revamp while its inventory system was unfinished ([dev blog](https://corporateclash.net/news/article/173)).

### Suggested order **[Inference]**

1. Get the current build running, and record how it behaves.
2. Confirm the Python version, then update Python and Panda3D together with the custom C++ parts.
3. Fix frame-rate-dependent logic, then raise the frame rate.
4. Add options, key rebinding and better window handling.
5. Remaster one small area from start to finish before committing to the rest.
6. Decide on Astron or OtpGo only if you need more than local play.

---

## 7. Gaps and open questions

- **Could not open:** TTR's own news posts, Wired's 2024 feature, MassivelyOP's history article, StrategyWiki, and Justia's trademark pages. TTR details therefore come from its wiki and Wikipedia.
- **Not confirmed:** TTR's server costs and daily player counts, which appeared only in snippets of a Wired repost.
- **Not confirmed:** Corporate Clash's launch date and its exact link to Project Altis.
- **Not confirmed:** any official Panda3D 1.11 release, or its Vulkan progress.
- **Not found:** the text of 37 CFR 201.40, or any Disney statement giving permission to a fan project.
- **Thin evidence:** what fans remember most.
- **Not reviewed:** the second half of Corporate Clash's 2022 changelog.
- **Minor [Conflict]:** the Bear species is dated 9 December 2005 in the [timeline](https://toontown.wiki.gg/wiki/Toontown_Online_Timeline) and 20 December in the [2005 notes](https://toontown.wiki.gg/wiki/Release_notes_(2005)).
- **Left out:** the [timeline](https://toontown.wiki.gg/wiki/Toontown_Online_Timeline) lists a "new gameplay engine" for 3 March 2006. The [2006 notes](https://toontown.wiki.gg/wiki/Release_notes_(2006)) did not mention it.
