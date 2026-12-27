# Toontown source reference

Reference for the codebase at `C:\OtherProjects\ToonTownTesting` ("Toontown School House"), written for whoever modernizes it.

**How to read this**

- Every number was taken from the source. Paths are relative to the repo root; `file.py:123` is a line number.
- Line numbers and values refer to a **frozen copy taken 2026-12-25 8:10:49 PM**, while a Python 3 port was being edited on branch `modernize/python3`. The live tree has moved since; "Files changed after the snapshot" at the end lists what differs.
- Nothing was run. No server, client or test was started. Statements about behaviour come from reading code. Where I call something a bug, that means "by reading"; confirm it in game before relying on it.
- "Defined" is not "working". Many systems have full tables and client code but an empty server class. Section 11 lists them.
- Level numbers: gag levels are written 1-7 here (0-6 in code). Cog suit levels are stored 0-based and shown +1 in game.
- What I could not settle from the source is listed under "Not verified" at the end of section 11.

**Contents**: 1 Architecture · 2 Toons · 3 Gags · 4 ToonTasks · 5 Cogs · 6 Battle · 7 Cog HQs, bosses, field offices · 8 Playgrounds, minigames, activities · 9 Holidays, chat, magic words · 10 Config · 11 Fork differences and system status · 12 Modernization notes · 13 Files changed after the snapshot

---

## 1. Architecture

### 1.1 Processes

| Process | Start | Role |
|---|---|---|
| Astron (`astrond`) | `win32/start_astron_server.bat`, config `astron/config/astrond.yml` | Message bus, object state, client gateway, database |
| UberDOG (UD) | `python -m toontown.uberdog.UDStart --base-channel 1000000` | Global services: login, friends, chat, parties, codes |
| AI (one per district) | `python -m toontown.ai.AIStart --base-channel 401000000 --max-channels 999999 --stateserver 4002 --district-name "Toon Valley"` | Runs the world: zones, cogs, battles, quests |
| Client | `python -m toontown.launcher.TTOffQuickStartLauncher` with `TTOFF_LOGIN_TOKEN` set | Panda3D game client |

`win32/start_all.bat` starts all four, in that order, after killing any running `astrond`/`ppython`. Linux and macOS have equivalents. `PPYTHON_PATH` holds the interpreter path the scripts use.

Astron roles (`astron/config/astrond.yml`):

| Role | Address / channel | Notes |
|---|---|---|
| Event logger | 127.0.0.1:7197 | |
| Message director | 127.0.0.1:7199 | AI and UD connect here |
| Client agent | 0.0.0.0:7198 | Version string `tto-dev`; client channels 1000000000-1009999999; heartbeat timeout 60000 |
| State server | control 4002 | |
| Database | control 4003 | IDs 100000000-399999999, YAML files in `astron/databases/astrondb` |
| DBSS | same ID range as the database | Loads stored objects (toons, estates) into the live state |

### 1.2 Code layout and class suffixes

| Path | Contents |
|---|---|
| `otp/` | Engine-neutral online layer: accounts, avatars, chat, friends, level editor base |
| `toontown/` | The game. Largest packages: `coghq` (311 files), `minigame` (131), `parties` (96), `safezone` (93), `cogdominium` (92), `estate` (91) |
| `libotp/`, `libtoontown/` | Python replacements for Disney's C++ libraries (nametags, movement; pet brains) |
| `astron/dclass/tto.dc` | Network schema |
| `config/` | `general.prc`, `dev.prc`, `prod.prc`, `spellbook.json` |
| `resources/` | Models, sounds, DNA (93 `.dna` files) |

Each network class comes in up to three versions: `DistributedX` (client), `DistributedXAI` (district), `DistributedXUD` (UberDOG). Imports in the DC file say which exist, for example `from toontown.toon import DistributedToon/AI/UD`. An `OV` suffix marks an owner view.

### 1.3 The DC file

`astron/dclass/tto.dc`: 3858 lines, 356 dclasses, 48 structs. It defines every field, its types, and who may send it (`clsend`, `ownsend`, `airecv`), who receives it (`broadcast`, `ownrecv`), and what is kept (`required`, `ram`, `db`). Client and server must have the same file: the client sends a hash of it when connecting (`otp/distributed/OTPClientRepository.py:435`).

| Class | Line | Notes |
|---|---|---|
| `Account` | 359 | `ACCOUNT_AV_SET`, `ESTATE_ID`, `ACCOUNT_AV_SET_DEL`, `CREATED`, `LAST_LOGIN`, `ACCOUNT_ID`, `ACCESS_LEVEL` |
| `DistributedToon` | 974 | The toon record. Fork-only fields at 1155-1162 |
| `DistributedSuitBase` | 1265 | Cogs |
| `DistributedBattleBase` | 1421 | Battles |
| `NewsManager` | 1985 | Holidays and invasions |
| `TTGameServicesManager` | 3818 | Login. The only UberDOG object clients may talk to before login |

New toon defaults (from the DC file): laff 15/15, jar 0 of 40 beans, bank 0 of 12000, gag pouch 20, throw and squirt unlocked (`[0,0,0,0,1,1,0]`), 1 ToonTask, 16 SOS cards, 10 wardrobe slots, 0 accessory slots, fish tank 20, twig rod, flower basket 20, 200 race tickets, 0 pink slips.

### 1.4 UberDOG services

Created in `toontown/uberdog/ToontownUberRepository.py`; IDs in `otp/distributed/OtpDoGlobals.py`.

| Service | Channel | State |
|---|---|---|
| `TTGameServicesManager` | 4670 | Works. Login, toon list, create, delete, play |
| `TTOffChatManager` | 4681 | Works. Typed chat and whispers |
| `DistributedDeliveryManager` | 4683 | Works. Tells toons that catalog deliveries are due |
| `DistributedPartyManager` | 4691 | Works. JSON or MySQL store |
| `AwardManager` | 4694 | Created, but missing from the `uberdogs` list in `astrond.yml` |
| `TTCodeRedemptionMgr` | 4695 | Works. JSON or MySQL store |
| `NonRepeatableRandomSource` | 4697 | Works |
| `TTOffFriendsManager` | 4707 | Works. Replaces Disney's friend managers |
| `CentralLogger` 4688, `AvatarFriendsManager` 4686, `PlayerFriendsManager` 4687, `TTSpeedchatRelay` 4712 | | Listed in `astrond.yml`; server classes are stubs |

### 1.5 AI start-up

`toontown/ai/ToontownAIRepository.py`, in order:

1. Create the district object and claim it on the state server.
2. Local managers: holidays, zones, pets, invasions, quests, cog pages, fish, factory/mint/office/club managers, promotions, cog suits, races.
3. Global objects: time, news, Welcome Valley, codes, catalog, trophies, parties, safe zones, tutorial, friends, estates, magic words, deliveries.
4. Zones: six playgrounds, four cog HQs, Toontown Speedway, Acorn Acres, golf, Welcome Valley.
5. Each street planner places its starting cog buildings.

DNA files describe each zone's scenery and markers (doors, trolley, ponds, cog paths). The AI reads them too, from `phase_X/dna/<hood>_<zone or sz>.dna`, to know where to create objects.

### 1.6 Launch to playground

| Step | Where |
|---|---|
| Launcher loads `.prc` files, mounts `resources`, reads `TTOFF_LOGIN_TOKEN` and `TTOFF_GAME_SERVER` | `toontown/launcher/TTOffQuickLauncher.py` |
| `ToonBase` starts, picks a server (`game-server` prc, then launcher, then 127.0.0.1; port 7198) | `toontown/toonbase/ToonBase.py:315` |
| Connect, send `CLIENT_HELLO` with DC hash and version | `otp/distributed/OTPClientRepository.py:435` |
| Log in through `TTGameServicesManager` | `otp/distributed/OTPClientRepository.py:490` |
| Shard list, then toon list, then Pick-a-Toon | `toontown/distributed/ToontownClientRepository.py:197` |
| UberDOG activates the toon and makes the client its owner | `otp/uberdog/GameServicesManagerUD.py` |
| Client builds `LocalToon` | `toontown/distributed/ToontownClientRepository.py:334` |
| Tutorial if not done and `force-tutorial` is on | `otp/distributed/OTPClientRepository.py:1413` |
| `PlayGame` loads the hood through a "quiet zone" | `toontown/distributed/PlayGame.py` |

### 1.7 Accounts and storage

**Login has no password check.** `DeveloperAccountDB` (`otp/uberdog/GameServicesManagerUD.py:48`) accepts any token and creates accounts with access level `TTOFF_DEVELOPER`. It is hard-coded at line 676, and its docstring mentions a `LocalAccountDB` that is not in the repo.

| Data | Stored in |
|---|---|
| Login token to account ID | `astron/databases/accounts.db` (Python `dbm.dumb`; key `accountdb-local-file`) |
| Accounts, toons, houses, estates, pets | Astron YAML files in `astron/databases/astrondb` |
| Gardens | `backups/gardens/garden_<toon id>.json` |
| Pet shop stock | `backups/pets/pets_<district>.json` |
| Cog buildings | `<server-data-folder><shard>_<branch>_buildings.json` |
| Race records, deleted furniture | JSON under `server-data-folder` (`backups/`) |
| Parties, invites, codes | JSON in `backups/`, or MySQL |

Because gardens, buildings and parties live outside the Astron database, backing up `astrondb` alone loses them.

An account has 6 toon slots. Typed names go to `PENDING` and nothing in the repo ever sets `APPROVED` (it is only read, at `toontown/uberdog/TTGameServicesManagerUD.py:310`), so typed names stay pending. Use a pattern name, or the `~SetName` magic word.

### 1.8 Zones

`toontown/toonbase/ToontownGlobals.py:152-217`, `toontown/hood/ZoneUtil.py`.

| Hood | Zone | Streets or areas |
|---|---|---|
| Moonlight Dock | 1000 | Barnacle 1100, Seaweed 1200, Lighthouse 1300 |
| Toontown Central | 2000 | Silly 2100, Loopy 2200, Punchline 2300 |
| The Brrrgh | 3000 | Walrus 3100, Sleet 3200, Polar 3300 |
| Melodyland | 4000 | Alto 4100, Baritone 4200, Tenor 4300 |
| Blossom Gardens | 5000 | Elm 5100, Maple 5200, Oak 5300 |
| Acorn Acres | 6000 | |
| Funny Farm | 7000 | Constant only; no hood is created |
| Toontown Speedway | 8000 | |
| Dreamland | 9000 | Lullaby 9100, Pajama 9200 |
| Bossbot HQ | 10000 | Lobby 10100; clubs 10500, 10600, 10700 |
| Sellbot HQ | 11000 | Lobby 11100; factory outside 11200, inside 11500 |
| Cashbot HQ | 12000 | Lobby 12100; mints 12500, 12600, 12700 |
| Lawbot HQ | 13000 | Lobby 13100; office lobby 13200; offices 13300, 13400, 13500, 13600 |
| Tutorial 15000, Estate 16000, Golf 17000, Party 18000 | | |
| Welcome Valley | 22000-61000 | Copies of Toontown Central (22000) and Toontown Speedway (23000) |
| Dynamic zones | 61000 and up | Buildings, battles, minigames, estates |

Within a hood, the last three digits tell the type: below 100 playground, 100-499 street, 500 and up interior. Each HQ exits to a playground: Sellbot to Blossom Gardens, Cashbot to Dreamland, Lawbot to the Brrrgh, Bossbot to Moonlight Dock.

Welcome Valley here is one fixed copy. `toontown/ai/WelcomeValleyManagerAI.py` does not balance population across copies.

---

## 2. Toons

### 2.1 Appearance

| Item | Count | Source |
|---|---|---|
| Species | 9: dog, cat, horse, mouse, rabbit, duck, monkey, bear, pig | `toontown/toon/ToonDNA.py:9` |
| Head types | 34 | `toontown/toon/ToonDNA.py:18` |
| Colours | 27 in total, 24 offered per gender | `toontown/toon/ToonDNA.py:1905` |
| Shirt textures / sleeves | 151 / 138 | lines 178, 376 |
| Shorts / girl bottoms | 58 / 63 | lines 514, 574 |
| Shirt styles / bottom styles sold | 161 / 121 | lines 668, 1236 |
| Hats / glasses / backpacks / shoes (styles) | 75 / 25 / 30 / 49 | lines 2171, 2247, 2273, 2304 |

Accessory counts leave out the "none" entry.

Accessory types are bit flags: hat 1, glasses 2, backpack 4, shoes 8 (`toontown/toon/ToonDNA.py:1701`). A new toon has 0 accessory slots; the accessory trunk raises that. `MaxAccessories` is 50.

### 2.2 Laff

Start 15, cap 137 (`toontown/toonbase/ToontownGlobals.py:106`). The sources add up exactly:

| Source | Laff | Where | Capped at 137? |
|---|---|---|---|
| Start | 15 | DC file | |
| ToonTasks | +85 (reaches 100) | `toontown/quest/Quests.py` | |
| Fishing: 1 per 10 species, 70 species | +7 | `toontown/fishing/FishManagerAI.py:97` | **No** |
| Gardening: 1 per 10 varieties, 40 varieties | +4 | `toontown/estate/DistributedEstateAI.py:310` | Yes |
| Golf: 1 per cup | +3 | `toontown/golf/DistributedGolfCourseAI.py:798` | **No** |
| Racing: 1 per cup | +3 | `toontown/racing/RaceManagerAI.py:331` | Yes |
| Cog suits: top cog at levels 15, 20, 30, 40, 50 in each of 4 departments | +20 | `toontown/toon/DistributedToonAI.py:1296` | Yes |
| **Total** | **137** | | |

At 0 laff in a battle or boss fight a toon loses its gags (`toontown/battle/DistributedBattleBaseAI.py:766`, `toontown/suit/DistributedBossCogAI.py:188`). `DistributedToonAI.loseCogParts` exists (2-4 parts), but I found no call to it.

### 2.3 Jellybeans

| Item | Value |
|---|---|
| Jar | 40 at start; ToonTasks raise it to 50, 60, 80, 100, 120, 150, 200, 250 |
| Bank | 12000 default (`toontown/toonbase/ToontownGlobals.py:1630`) |
| Overflow | `addMoney` puts what does not fit in the jar into the bank (`toontown/toon/DistributedToonAI.py:2434`) |
| Income | Minigames, fishing, ToonTasks, parties, CFO unites |
| Emblems | Second currency (silver/gold) from Lawbot field offices, `want-emblems` |

The working bank is the furniture `DistributedBankAI`. `DistributedBankMgrAI.transferMoney` is an empty stub.

### 2.4 Estates

`toontown/estate/HouseGlobals.py`, `EstateManagerAI.py`.

- One estate per account with 6 house plots (one per toon slot), created when first visited. Its ID is on the account object. 6 house types.
- Day/night cycle 2700 s. Up to 45 house items, 30 mailbox items (`toontown/toonbase/ToontownGlobals.py:41-47`).
- Doodles, gardens, a fishing pond and treasures are here.

### 2.5 Doodles

Prices `toontown/pets/PetConstants.py:57`, tricks `toontown/pets/PetTricks.py:31`. Pet shops: zones 2522, 1510, 3511, 4508, 5505, 9508. Stock is reseeded daily.

| Playground | TTC | DD | DG | MM | Brrrgh | DL |
|---|---|---|---|---|---|---|
| Price (beans) | 100-500 | 600-1700 | 1000-2500 | 1500-3000 | 2500-4000 | 3000-5000 |

| Trick | Jump | Beg | Play dead | Rollover | Backflip | Dance | Speak |
|---|---|---|---|---|---|---|---|
| Accuracy | 1.0 | .9 | .8 | .7 | .6 | .5 | .4 |
| Heal | 5-10 | 6-12 | 7-14 | 8-16 | 9-18 | 10-20 | 11-22 |

Aptitude runs .5 to .97 and rises .0005 per use. In battle the heal is interpolated across the range by aptitude (`toontown/battle/BattleCalculatorAI.py:1584`).

### 2.6 Gardening

`toontown/estate/GardenGlobals.py`, `GardenManagerAI.py`. Needs `want-gardening` (on in `general.prc`).

- Per house: 8 trees, 10 flower plots, 1 statue, 5 flower boxes.
- 49 gag trees (7 tracks x 7 levels) and 8 flower species with 40 varieties: daisy 8, lily 8, carnation 5, pansy 5, rose 5, daffodil 4, tulip 3, petunia 2.
- Growth, water and wilting go by real days: water drops 1 a day, plants wilt at -2.
- **Organic gags**: a gag is organic when its tree is grown past the second threshold, is not wilted, and every lower tree in the track also qualifies (`GardenManagerAI.py:177`). The bonus is +10%, at least 1.
- Skill needed: shovels 80/160/320/640, watering cans 100/200/400/1000 (tin, bronze, silver, gold).

### 2.7 Fishing

`toontown/fishing/FishGlobals.py`.

| Rod | Twig | Bamboo | Wood | Steel | Gold |
|---|---|---|---|---|---|
| Price | 0 | 400 | 800 | 1200 | 2000 |
| Cost per cast | 1 | 2 | 3 | 4 | 5 |
| Max fish weight | 4 | 8 | 12 | 16 | 20 |
| Bean catch | 10 | 20 | 30 | 75 | 150 |

A cast rolls 0-100: up to 93 a fish, 94 beans, otherwise an old boot (line 22). ToonTask items take priority. Value = `ceil(15*((0.2*rarity)^1.5 + (weight*0.003125)^1.1))` (line 698), doubled on fishing holidays. Bucket holds 20. **Fish bingo**: rules exist (`BingoGlobals.py`), but the server manager is a stub.

### 2.8 Racing

`toontown/racing/RaceGlobals.py:251`. Up to 4 racers. Tickets are a separate currency, max 99999.

| Track (forward, reverse ID) | Qualify s | Battle fee | Circuit fee |
|---|---|---|---|
| Screwball Stadium (0, 1) | 240 | 50 | 500 |
| Corkscrew Coliseum (60, 61) | 335 | 75 | 1000 |
| Rustic Raceway (20, 21) | 360 | 100 | 500 |
| Airborne Acres (62, 63) | 480 | 150 | 1000 |
| City Circuit (40, 41) | 480 | 300 | 500 |
| Blizzard Boulevard (64, 65) | 480 | 400 | 1000 |

Practice pays 20 tickets. Prize multipliers by place 3 / 1 / .5 / .15. Circuits give 10/8/6/4 points over 3 tracks. Race gags: banana, turbo, anvil, pie. Karts: Cruiser 100, Toon Utility Vehicle 2500, Roadster 7500 tickets (`KartDNA.py:15`). 30 trophies and 3 cups.

### 2.9 Golf

`toontown/golf/GolfGlobals.py:31`. Three courses of 3, 6 and 9 holes, picked at random from pools of 11, 30 and 32 out of 36 holes; hard holes are weighted up. Up to 4 players. 60 s to aim. Max 6 swings, 7 on par-4 holes. 30 trophies; every 10 give a cup and +1 laff.

### 2.10 Cattlelog

`toontown/catalog/`. A new issue per toon every 7 days, on a 78-week cycle. Back-issue price x1.2, sale x0.75 (`CatalogItem.py:14`). 19 item types and 145 furniture entries.

| Delivery time (minutes) | Items |
|---|---|
| 0 | Default |
| 1 | Garden starter, rental |
| 60 | Clothing, accessories, wallpaper, flooring and similar |
| 240 | Windows |
| 1440 | Furniture, fishing poles, garden accelerator |

`want-instant-delivery` skips the wait but does not work for gifts (`GiftAvatarAI.py:114` says so).

### 2.11 Parties

`toontown/parties/PartyGlobals.py`. 30 minutes, 20 toons, one hosted party per toon at a time, 95% refund on cancel, minimum cost 100. The host plans on an 18x15 grid.

| Activity | Cost | | Activity | Cost |
|---|---|---|---|---|
| Cannon | 50 | | Tug of war | 200 |
| Trampoline | 50 | | Fireworks | 200 |
| Jukebox / Jukebox40 | 75 / 150 | | Catch, Cog-o-war | 300 each |
| Decorations | 10 or 25 | | Dance floor, 10 / 20 moves | 300 / 600 |

`MaxPlannedYear` is 2030 (line 21): parties cannot be planned after that until someone raises it.

---

## 3. Gags

All in `toontown/toonbase/ToontownBattleGlobals.py`.

### 3.1 Names, damage, accuracy

Damage grows from min to max with experience inside the level. Accuracy is the gag's base value; see 6.2 for the full formula.

| Track | | L1 | L2 | L3 | L4 | L5 | L6 | L7 |
|---|---|---|---|---|---|---|---|---|
| **Toon-Up** | name | Feather | Megaphone | Lipstick | Bamboo Cane | Pixie Dust | Juggling Balls | High Dive |
| | heal | 8-10 | 15-18 | 25-30 | 40-45 | 60-70 | 90-120 | 210 |
| | accuracy | 70 | 70 | 70 | 70 | 70 | 70 | 100 |
| **Trap** | name | Banana Peel | Rake | Marbles | Quicksand | Trapdoor | TNT | Railroad |
| | damage | 10-12 | 18-20 | 30-35 | 45-50 | 60-70 | 90-180 | 195 |
| | accuracy | always hits | | | | | | |
| **Lure** | name | $1 Bill | Small Magnet | $5 Bill | Big Magnet | $10 Bill | Hypno-Goggles | Presentation |
| | accuracy | 50 | 50 | 60 | 60 | 70 | 70 | 90 |
| | organic or prop | 60 | 60 | 70 | 70 | 80 | 80 | 100 |
| | rounds | 2 | 2 | 3 | 3 | 4 | 4 | 15 |
| **Sound** | name | Bike Horn | Whistle | Bugle | Aoogah | Elephant Trunk | Foghorn | Opera Singer |
| | damage | 3-4 | 5-7 | 9-11 | 14-16 | 19-21 | 25-50 | 90 |
| | accuracy | 95 | 95 | 95 | 95 | 95 | 95 | 95 |
| **Throw** | name | Cupcake | Fruit Pie Slice | Cream Pie Slice | Whole Fruit Pie | Whole Cream Pie | Birthday Cake | Wedding Cake |
| | damage | 4-6 | 8-10 | 14-17 | 24-27 | 36-40 | 48-100 | 120 |
| | accuracy | 75 | 75 | 75 | 75 | 75 | 75 | 75 |
| **Squirt** | name | Squirting Flower | Glass of Water | Squirt Gun | Seltzer Bottle | Fire Hose | Storm Cloud | Geyser |
| | damage | 3-4 | 6-8 | 10-12 | 18-21 | 27-30 | 36-80 | 105 |
| | accuracy | 95 | 95 | 95 | 95 | 95 | 95 | 95 |
| **Drop** | name | Flower Pot | Sandbag | Anvil | Big Weight | Safe | Grand Piano | Toontanic |
| | damage | 10 | 18 | 30 | 45 | 60 | 85-170 | 180 |
| | accuracy | 50 | 50 | 50 | 50 | 50 | 50 | 50 |

Tables: damage line 638, accuracy line 581, lure bonus accuracy line 630, lure rounds `toontown/battle/BattleCalculatorAI.py:18`.

**Targets** (lines 689, 717): sound always hits every cog. Toon-Up and lure hit everyone at levels 2, 4, 6 and 7, one target otherwise. The other tracks hit one cog, except their level 7, which hits all.

### 3.2 Experience needed

| Track | L1 | L2 | L3 | L4 | L5 | L6 | L7 |
|---|---|---|---|---|---|---|---|
| Toon-Up | 0 | 20 | 200 | 800 | 2000 | 6000 | 10000 |
| Trap, Lure | 0 | 20 | 100 | 800 | 2000 | 6000 | 10000 |
| Sound | 0 | 40 | 200 | 1000 | 2500 | 7500 | 10000 |
| Throw, Squirt | 0 | 10 | 50 | 400 | 2000 | 6000 | 10000 |
| Drop | 0 | 20 | 100 | 500 | 2000 | 6000 | 10000 |

Line 44. Past 10000 each further 500 earns another level 7 gag. At most 200 experience per track per battle (line 103).

### 3.3 Carry limits

Per gag level, by the highest level unlocked in the track (line 121):

| Highest | All tracks but trap | Trap |
|---|---|---|
| 1 | 10 | 5 |
| 2 | 10, 5 | 7, 3 |
| 3 | 15, 10, 5 | 10, 7, 3 |
| 4 | 20, 15, 10, 5 | 15, 10, 7, 3 |
| 5 | 25, 20, 15, 10, 3 | 15, 15, 10, 5, 3 |
| 6 | 30, 25, 20, 15, 7, 3 | 20, 15, 15, 10, 5, 2 |
| 7 | 30, 25, 20, 15, 7, 3, 1 | 20, 15, 15, 10, 5, 2, 1 |

The pouch total also applies: 20 at start, raised by ToonTasks to 25, 30, 35, 40, 50, 60, 70, 80.

### 3.4 Damage formula and bonuses

`getAvPropDamage` (line 725): `floor((min(exp, maxE) - minE) / ((maxE - minE + 1) / (maxD - minD + 1))) + minD`.

- Organic gag: +10%, at least 1. A street prop gives the same bonus: hydrant for squirt, mailbox for throw, trash can for Toon-Up (line 41). They do not stack unless `prop-and-organic-bonus-stack` is on.
- The AI switches all three prop bonuses on at start-up (`toontown/ai/HolidayManagerAI.py:26`).

---

## 4. ToonTasks

`toontown/quest/Quests.py`: 1469 quests (line 2021), 291 rewards (line 18680), 50 tiers numbered 0-49. A toon moves up a tier once it has every required reward. Finishing a task heals the toon fully (`toontown/quest/QuestManagerAI.py:204`).

| Tier | Area | Quests | Required rewards | Laff after |
|---|---|---|---|---|
| 0 | TTC | 15 | +1 laff | 16 |
| 1 | TTC | 10 | Choose a gag track | 16 |
| 2 | TTC | 86 | +9 laff, pouch 25, 2 tasks, jar 50, 15 track frames, teleport TTC | 25 |
| 3 | TTC | 19 | Track finished | 25 |
| 4 | DD | 18 | Choose a track | 25 |
| 5 | DD | 79 | +9, pouch 30, jar 60, 15 frames, teleport DD | 34 |
| 6 | DD | 36 | Track finished | 34 |
| 7 | DG | 121 | +9, pouch 35, 3 tasks, jar 80, teleport DG | 43 |
| 8 | MM | 28 | Choose a track | 43 |
| 9 | MM | 92 | +9, pouch 40, jar 100, 15 frames, teleport MM | 52 |
| 10 | MM | 40 | Track finished | 52 |
| 11 | Brrrgh | 60 | Choose a track | 52 |
| 12 | Brrrgh | 160 | +9, pouch 50, 4 tasks, jar 120, 15 frames, teleport Brrrgh | 61 |
| 13 | Brrrgh | 59 | Track finished | 61 |
| 14 | DL | 154 | +10, pouch 60, jar 150, teleport DL, Cashbot parts | 71 |
| 15 | DL | 150 | +10, pouch 70, jar 200, Cashbot parts | 81 |
| 16 | DL | 114 | +10, Cashbot parts | 91 |
| 17 | DL | 126 | +9, pouch 80, jar 250, Cashbot parts | 100 |
| 18-31 | Lawbot HQ | 2 each | One Lawbot suit part per tier (14) | 100 |
| 32-48 | Bossbot HQ | 2 each, 1 in tier 48 | One Bossbot suit part per tier (17) | 100 |
| 49 | Elder | 41 | Repeats: beans 500-1300, clothing, cheesy effects, Cashbot parts | 100 |

- A track takes 15 frames. Offered tracks depend on what the toon already has (`chooseTrackChoiceQuest`, line 17861).
- Task types by count: defeat a cog type 424, cogs by level 200, visit 142, cogs by department 136, recover an item 116, buildings 98, deliver an item 86. The rest cover newbies, factories, mints, supervisors, skelecogs, v2.0 cogs, VP, CFO and rescues.
- There are **no** tasks for the CJ, CEO, DA offices, country clubs or field offices. The matching hooks in `QuestManagerAI.py` (lines 65, 90, 102) are empty.
- Recovering items uses a rising chance after misses (`calcRecoverChance`, line 112).

NPCs: 651 entries in `toontown/toon/NPCToons.py:225`, of which 477 regular, 93 HQ officers, 23 fishermen, 18 pet clerks, 12 gag shop clerks, 12 party planners, 7 tailors, 4 kart clerks.

---

## 5. Cogs

### 5.1 Core rules

`toontown/battle/SuitBattleGlobals.py:114`, `toontown/suit/SuitDNA.py`.

- 4 departments x 8 cogs. A cog of tier *n* has levels *n* to *n*+4.
- **Health = (level + 1) x (level + 2)** for levels 1-11. **Level 12 is 200**, not the formula's 182. The table is written out by hand, so a new level needs a new row.
- Defense lowers toon accuracy. It rises by 5 per tier: 2/5/10/12/15 for tier 1 up to 35/40/45/50/55 for tier 8.
- "Level-roll" is the chance of each of the cog's five levels when none is specified.

**Bossbot**

| Code | Name | Tier | Levels | HP by level | Defense | Level-roll freq % | Attacks: damage / accuracy % / pick % per level (G = hits all toons) |
|---|---|---|---|---|---|---|---|
| f | Flunky | 1 | 1-5 | 6/12/20/30/42 | 2/5/10/12/15 | 50/30/10/5/5 | PoundKey 2/2/3/4/6 · 75/75/80/80/90 · 30/35/40/45/50; Shred 3/4/5/6/7 · 50/55/60/65/70 · 10/15/20/25/30; ClipOnTie 1/1/2/2/3 · 75/80/85/90/95 · 60/50/40/30/20 |
| p | Pencil Pusher | 2 | 2-6 | 12/20/30/42/56 | 5/10/15/20/25 | 50/30/10/5/5 | FountainPen 2/3/4/6/9 · 75 · 20; RubOut 4/5/6/8/12 · 75 · 20; FingerWag 1/2/2/3/4 · 75 · 35/30/25/20/15; WriteOff 4/6/8/10/12 · 75 · 5/10/15/20/25; FillWithLead 3/4/5/6/7 · 75 · 20 |
| ym | Yesman | 3 | 3-7 | 20/30/42/56/72 | 10/15/20/25/30 | 50/30/10/5/5 | RubberStamp 2/2/3/3/4 · 75 · 35; RazzleDazzle 1 · 50 · 25/20/15/10/5; Synergy (G) 4/5/6/7/8 · 50/60/70/80/90 · 5/10/15/20/25; TeeOff 3/3/4/4/5 · 50/60/70/80/90 · 35 |
| mm | Micromanager | 4 | 4-8 | 30/42/56/72/90 | 15/20/25/30/35 | 50/30/10/5/5 | Demotion 6/8/12/15/18 · 50/60/70/80/90 · 30; FingerWag 4/6/9/12/15 · 50/60/70/80/90 · 10; FountainPen 3/4/6/8/10 · 50/60/70/80/90 · 15; BrainStorm 4/6/9/12/15 · 5 · 25; BuzzWord 4/6/9/12/15 · 50/60/70/80/90 · 20 |
| ds | Downsizer | 5 | 5-9 | 42/56/72/90/110 | 20/25/30/35/40 | 50/30/10/5/5 | Canned 5/6/8/10/12 · 60/75/80/85/90 · 25; Downsize 8/9/11/13/15 · 50/65/70/75/80 · 35; PinkSlip 4/5/6/7/8 · 60/65/75/80/85 · 25; Sacked 5/6/7/8/9 · 50 · 15 |
| hh | Head Hunter | 6 | 6-10 | 56/72/90/110/132 | 25/30/35/40/45 | 50/30/10/5/5 | FountainPen 5/6/8/10/12 · 60/75/80/85/90 · 15; GlowerPower 7/8/10/12/13 · 50/60/70/80/90 · 20; HalfWindsor 8/10/12/14/16 · 60/65/70/75/80 · 20; HeadShrink 10/12/15/18/21 · 65/75/80/85/95 · 35; Rolodex 6/7/8/9/10 · 60/65/70/75/80 · 10 |
| cr | Corporate Raider | 7 | 7-11 | 72/90/110/132/156 | 30/35/40/45/50 | 50/30/10/5/5 | Canned 6/7/8/9/10 · 60/75/80/85/90 · 20; EvilEye 12/15/18/21/24 · 60/70/75/80/90 · 35; PlayHardball 7/8/12/15/16 · 60/65/70/75/80 · 30; PowerTie 10/12/14/16/18 · 65/75/80/85/95 · 15 |
| tbc | The Big Cheese | 8 | 8-12 | 90/110/132/156/200 | 35/40/45/50/55 | 50/30/10/5/5 | CigarSmoke 10/12/15/18/20 · 55/65/75/85/95 · 20; FloodTheMarket 14/16/18/20/22 · 70/75/85/90/95 · 10; SongAndDance 14/15/17/19/20 · 60/65/70/75/80 · 20; TeeOff 8/11/14/17/20 · 55/65/70/75/80 · 50 |

**Lawbot**

| Code | Name | Tier | Levels | HP by level | Defense | Level-roll freq % | Attacks: damage / accuracy % / pick % per level (G = hits all toons) |
|---|---|---|---|---|---|---|---|
| bf | Bottom Feeder | 1 | 1-5 | 6/12/20/30/42 | 2/5/10/12/15 | 50/30/10/5/5 | RubberStamp 2/3/4/5/6 · 75/80/85/90/95 · 20; Shred 2/4/6/8/10 · 50/55/60/65/70 · 20; Watercooler 3/4/5/6/7 · 95 · 10; PickPocket 1/1/2/2/3 · 25/30/35/40/45 · 50 |
| b | Bloodsucker | 2 | 2-6 | 12/20/30/42/56 | 5/10/15/20/25 | 50/30/10/5/5 | EvictionNotice 1/2/3/3/4 · 75 · 20; RedTape 2/3/4/6/9 · 75 · 20; Withdrawal 6/8/10/12/14 · 95 · 10; Liquidate 2/3/4/6/9 · 50/60/70/80/90 · 50 |
| dt | Double Talker | 3 | 3-7 | 20/30/42/56/72 | 10/15/20/25/30 | 50/30/10/5/5 | RubberStamp 1 · 50/60/70/80/90 · 5; BounceCheck 1 · 50/60/70/80/90 · 5; BuzzWord 1/2/3/5/6 · 50/60/70/80/90 · 20; DoubleTalk 6/6/9/13/18 · 50/60/70/80/90 · 25; Jargon 3/4/6/9/12 · 50/60/70/80/90 · 25; MumboJumbo 3/4/6/9/12 · 50/60/70/80/90 · 20 |
| ac | Ambulance Chaser | 4 | 4-8 | 30/42/56/72/90 | 15/20/25/30/35 | 50/30/10/5/5 | Shake (G) 4/6/9/12/15 · 75 · 15; RedTape 6/8/12/15/19 · 75 · 30; Rolodex 3/4/5/6/7 · 75 · 20; HangUp 2/3/4/5/6 · 75 · 35 |
| bs | Back Stabber | 5 | 5-9 | 42/56/72/90/110 | 20/25/30/35/40 | 50/30/10/5/5 | GuiltTrip (G) 8/11/13/15/18 · 60/75/80/85/90 · 40; RestrainingOrder 6/7/9/11/13 · 50/65/70/75/90 · 25; FingerWag 5/6/7/8/9 · 50/55/65/75/80 · 35 |
| sd | Spin Doctor | 6 | 6-10 | 56/72/90/110/132 | 25/30/35/40/45 | 50/30/10/5/5 | ParadigmShift (G) 9/10/13/16/17 · 60/75/80/85/90 · 30; Quake (G) 8/10/12/14/16 · 60/65/70/75/80 · 20; Spin 10/12/15/18/20 · 70/75/80/85/90 · 35; WriteOff 6/7/8/9/10 · 60/65/75/85/90 · 15 |
| le | Legal Eagle | 7 | 7-11 | 72/90/110/132/156 | 30/35/40/45/50 | 50/30/10/5/5 | EvilEye 10/11/13/15/16 · 60/75/80/85/90 · 20; Jargon 7/9/11/13/15 · 60/70/75/80/90 · 15; Legalese 11/13/16/19/21 · 55/65/75/85/95 · 35; PeckingOrder 12/15/17/19/22 · 70/75/80/85/95 · 30 |
| bw | Big Wig | 8 | 8-12 | 90/110/132/156/200 | 35/40/45/50/55 | 50/30/10/5/5 | PowerTrip (G) 10/11/13/15/16 · 75/80/85/90/95 · 50; ThrowBook 13/15/17/19/21 · 80/85/85/85/90 · 50 |

**Cashbot**

| Code | Name | Tier | Levels | HP by level | Defense | Level-roll freq % | Attacks: damage / accuracy % / pick % per level (G = hits all toons) |
|---|---|---|---|---|---|---|---|
| sc | Short Change | 1 | 1-5 | 6/12/20/30/42 | 2/5/10/12/15 | 50/30/10/5/5 | Watercooler 2/2/3/4/6 · 50 · 20; BounceCheck 3/5/7/9/11 · 75/80/85/90/95 · 15; ClipOnTie 1/1/2/2/3 · 50 · 25; PickPocket 2/2/3/4/6 · 95 · 40 |
| pp | Penny Pincher | 2 | 2-6 | 12/20/30/42/56 | 5/10/15/20/25 | 50/30/10/5/5 | BounceCheck 4/5/6/8/12 · 75 · 45; FreezeAssets 2/3/4/6/9 · 75 · 20; FingerWag 1/2/3/4/6 · 50 · 35 |
| tw | Tightwad | 3 | 3-7 | 20/30/42/56/72 | 10/15/20/25/30 | 50/30/10/5/5 | Fired 3/4/5/5/6 · 75 · 75/5/5/5/5; GlowerPower 3/4/6/9/12 · 95 · 10/15/20/25/30; FingerWag 3/3/4/4/5 · 75 · 5/70/5/5/5; FreezeAssets 3/4/6/9/12 · 75 · 5/5/65/5/30; BounceCheck 5/6/9/13/18 · 75 · 5/5/5/60/30 |
| bc | Bean Counter | 4 | 4-8 | 30/42/56/72/90 | 15/20/25/30/35 | 50/30/10/5/5 | Audit 4/6/9/12/15 · 95 · 20; Calculate 4/6/9/12/15 · 75 · 25; Tabulate 4/6/9/12/15 · 75 · 25; WriteOff 4/6/9/12/15 · 95 · 30 |
| nc | Number Cruncher | 5 | 5-9 | 42/56/72/90/110 | 20/25/30/35/40 | 50/30/10/5/5 | Audit 5/6/8/10/12 · 60/75/80/85/90 · 15; Calculate 6/7/9/11/13 · 50/65/70/75/80 · 30; Crunch 8/9/11/13/15 · 60/65/75/80/85 · 35; Tabulate 5/6/7/8/9 · 50 · 20 |
| mb | Money Bags | 6 | 6-10 | 56/72/90/110/132 | 25/30/35/40/45 | 50/30/10/5/5 | Liquidate 10/12/14/16/18 · 60/75/80/85/90 · 30; MarketCrash 8/10/12/14/16 · 60/65/70/75/80 · 45; PowerTie 6/7/8/9/10 · 60/65/75/85/90 · 25 |
| ls | Loan Shark | 7 | 7-11 | 72/90/110/132/156 | 30/35/40/45/50 | 50/30/10/5/5 | Bite 10/11/13/15/16 · 60/75/80/85/90 · 30; Chomp 12/15/18/21/24 · 60/70/75/80/90 · 35; PlayHardball 9/11/12/13/15 · 55/65/75/85/95 · 20; WriteOff 6/8/10/12/14 · 70/75/80/85/95 · 15 |
| rb | Robber Baron | 8 | 8-12 | 90/110/132/156/200 | 35/40/45/50/55 | 50/30/10/5/5 | PowerTrip (G) 11/14/16/18/21 · 60/65/70/75/80 · 50; TeeOff 10/12/14/16/18 · 60/65/75/85/90 · 50 |

**Sellbot**

| Code | Name | Tier | Levels | HP by level | Defense | Level-roll freq % | Attacks: damage / accuracy % / pick % per level (G = hits all toons) |
|---|---|---|---|---|---|---|---|
| cc | Cold Caller | 1 | 1-5 | 6/12/20/30/42 | 2/5/10/12/15 | 50/30/10/5/5 | FreezeAssets 1 · 90 · 5/10/15/20/25; PoundKey 2/2/3/4/5 · 75/80/85/90/95 · 25; DoubleTalk 2/3/4/6/8 · 50/55/60/65/70 · 25; HotAir 3/4/6/8/10 · 50 · 45/40/35/30/25 |
| tm | Telemarketer | 2 | 2-6 | 12/20/30/42/56 | 5/10/15/20/25 | 50/30/10/5/5 | ClipOnTie 2/2/3/3/4 · 75 · 15; PickPocket 1 · 75 · 15; Rolodex 4/6/7/9/12 · 50 · 30; DoubleTalk 4/6/7/9/12 · 75/80/85/90/95 · 40 |
| nd | Name Dropper | 3 | 3-7 | 20/30/42/56/72 | 10/15/20/25/30 | 50/30/10/5/5 | RazzleDazzle 4/5/6/9/12 · 75/80/85/90/95 · 30; Rolodex 5/6/7/10/14 · 95 · 40; Synergy (G) 3/4/6/9/12 · 50 · 15; PickPocket 2 · 95 · 15 |
| gh | Glad Hander | 4 | 4-8 | 30/42/56/72/90 | 15/20/25/30/35 | 50/30/10/5/5 | RubberStamp 4/3/3/2/1 · 90/70/50/30/10 · 40/30/20/10/5; FountainPen 3/3/2/1/1 · 70/60/50/40/30 · 40/30/20/10/5; Filibuster 4/6/9/12/15 · 30/40/50/60/70 · 10/20/30/40/45; Schmooze 5/7/11/15/20 · 55/65/75/85/95 · 10/20/30/40/45 |
| ms | Mover & Shaker | 5 | 5-9 | 42/56/72/90/110 | 20/25/30/35/40 | 50/30/10/5/5 | BrainStorm 5/6/8/10/12 · 60/75/80/85/90 · 15; HalfWindsor 6/9/11/13/16 · 50/65/70/75/80 · 20; Quake (G) 9/12/15/18/21 · 60/65/75/80/85 · 20; Shake (G) 6/8/10/12/14 · 70/75/80/85/90 · 25; Tremor (G) 5/6/7/8/9 · 50 · 20 |
| tf | Two-Face | 6 | 6-10 | 56/72/90/110/132 | 25/30/35/40/45 | 50/30/10/5/5 | EvilEye 10/12/14/16/18 · 60/75/80/85/90 · 30; HangUp 7/8/10/12/13 · 50/60/70/80/90 · 15; RazzleDazzle 8/10/12/14/16 · 60/65/70/75/80 · 30; RedTape 6/7/8/9/10 · 60/65/75/85/90 · 25 |
| m | The Mingler | 7 | 7-11 | 72/90/110/132/156 | 30/35/40/45/50 | 50/30/10/5/5 | BuzzWord 10/11/13/15/16 · 60/75/80/85/90 · 20; ParadigmShift (G) 12/15/18/21/24 · 60/70/75/80/90 · 25; PowerTrip (G) 10/13/14/15/18 · 60/65/70/75/80 · 15; Schmooze 7/8/12/15/16 · 55/65/75/85/95 · 30; TeeOff 8/9/10/11/12 · 70/75/80/85/95 · 10 |
| mh | Mr. Hollywood | 8 | 8-12 | 90/110/132/156/200 | 35/40/45/50/55 | 50/30/10/5/5 | PowerTrip (G) 10/12/15/18/20 · 55/65/75/85/95 · 50; RazzleDazzle 8/11/14/17/20 · 70/75/85/90/95 · 50 |

`FiveOClockShadow`, `Gavel`, `ReOrg` and `SandTrap` attacks are defined, but no cog uses them.

**Variants**

| Variant | Meaning |
|---|---|
| Skelecog | A look only: same stats, different model. Found in factories, mints, offices, clubs and boss fights |
| v2.0 | `skeleRevives` above 0. At 0 health it returns as a skelecog at full health (`toontown/suit/DistributedSuitBaseAI.py:92`). It skips its attack in the round it revives. Gives double merits |

### 5.2 Streets

`toontown/suit/SuitPlannerBase.py:14`. Percentages are Bossbot / Lawbot / Cashbot / Sellbot.

| Street | Cogs | Levels | Mix % | | Street | Cogs | Levels | Mix % |
|---|---|---|---|---|---|---|---|---|
| Silly 2100 | 5-15 | 1-3 | 25/25/25/25 | | Alto 4100 | 1-5 | 2-4 | 0/0/50/50 |
| Loopy 2200 | 3-10 | 1-3 | 10/70/10/10 | | Baritone 4200 | 1-5 | 3-6 | 0/0/90/10 |
| Punchline 2300 | 3-10 | 1-3 | 10/10/40/40 | | Tenor 4300 | 1-5 | 3-6 | 50/50/0/0 |
| Barnacle 1100 | 1-5 | 2-4 | 90/10/0/0 | | Elm 5100 | 1-5 | 2-4 | 0/20/10/70 |
| Seaweed 1200 | 1-5 | 3-6 | 0/0/90/10 | | Maple 5200 | 1-5 | 3-6 | 10/70/0/20 |
| Lighthouse 1300 | 1-5 | 3-6 | 40/40/10/10 | | Oak 5300 | 1-5 | 3-6 | 5/5/5/85 |
| Walrus 3100 | 1-5 | 5-7 | 90/10/0/0 | | Lullaby 9100 | 1-5 | 6-9 | 25/25/25/25 |
| Sleet 3200 | 1-5 | 5-7 | 10/20/30/40 | | Pajama 9200 | 1-5 | 6-9 | 5/5/85/5 |
| Polar 3300 | 1-5 | 7-9 | 5/85/5/5 | | Sellbot HQ 11000 | 3-15 | 4-6 | Sellbot |
| Factory outside 11200 | 10-20 | 4-6 | Sellbot | | Cashbot HQ 12000 | 10-20 | 7-9 | Cashbot |
| Lawbot HQ 13000 | 10-20 | 8-10 | Lawbot | | Bossbot HQ | none | | |

The planner tops up numbers every 10 s and re-plans every 300 s; hard limit 50 cogs per street (`toontown/suit/DistributedSuitPlannerAI.py`).

### 5.3 Cog buildings

`toontown/building/SuitBuildingGlobals.py:2`.

| Level | Floors | Cog levels | Boss level | Level pool per floor | Floor multipliers |
|---|---|---|---|---|---|
| 1 | 1 | 1-3 | 4 | 8-10 | 1 |
| 2 | 1-2 | 2-4 | 5 | 8-10 | 1, 1.2 |
| 3 | 1-3 | 3-5 | 6 | 8-10 | 1, 1.3, 1.6 |
| 4 | 2-3 | 4-6 | 7 | 8-10 | 1, 1.4, 1.8 |
| 5 | 2-4 | 5-7 | 8 | 8-10 | 1, 1.6, 1.8, 2 |
| 6 | 3-4 | 6-8 | 9 | 10-12 | 1, 1.6, 2, 2.4 |
| 7 | 3-5 | 7-9 | 10 | 10-14 | 1, 1.6, 1.8, 2.2, 2.4 |
| 8 | 4-5 | 8-10 | 11 | 12-16 | 1, 1.8, 2.4, 3, 3.2 |
| 9 | 5 | 9-11 | 12 | 14-20 | 1.4, 1.8, 2.6, 3.4, 4 |

The pool is spent on cogs until it runs out; 1-4 start active and the rest join as reserves. Rows 9-16 of the same table feed the boss battles (7.4).

`cogdo-ratio` 0.5 decides how often a takeover becomes a field office; only Sellbot and Lawbot ones are made. Buildings are saved to JSON and survive restarts.

### 5.4 Invasions

`toontown/suit/SuitInvasionManagerAI.py`. Doubles gag experience and merits. Lasts until the cog count is used up or `count x invasion-time-per-suit` (1.2 s) passes.

**Nothing starts invasions on its own.** The only triggers are the `~SpawnInvasion` word and a CJ invasion summons (always 1000 cogs, `toontown/toon/DistributedToonAI.py:3271`).

By reading, the count of released cogs keeps rising with no invasion running, and `startInvasion` does not reset it, so an invasion may end early. Worth a quick test.

### 5.5 Cog suits and promotion

`toontown/coghq/CogDisguiseGlobals.py`, `PromotionManagerAI.py`.

| Department | Parts | Parts come from | Currency | Runs for |
|---|---|---|---|---|
| Sellbot | 10 | Factory foreman | Merits | VP |
| Cashbot | 12 | ToonTasks, tiers 14-17 and 49 | Cogbucks | CFO |
| Lawbot | 14 | ToonTasks, tiers 18-31 | Jury notices | CJ |
| Bossbot | 17 | ToonTasks, tiers 32-48 | Stock options | CEO |

Merits per cog = `round(level x 0.5)`, x2 for v2.0, x the facility or invasion multiplier. Needs a full suit. Virtual cogs give none.

Total to go through each cog's levels (tier 1 to tier 8):

| Dept | T1 | T2 | T3 | T4 | T5 | T6 | T7 | T8 (to level 50) |
|---|---|---|---|---|---|---|---|---|
| Sellbot | 340 | 520 | 860 | 1380 | 2240 | 3620 | 5860 | 82680 |
| Cashbot | 520 | 860 | 1380 | 2240 | 3620 | 5860 | 9480 | 133800 |
| Lawbot | 860 | 1380 | 2240 | 3620 | 5860 | 9480 | 15340 | 216480 |
| Bossbot | 1380 | 2240 | 3620 | 5860 | 9480 | 15340 | 24820 | 350030 |

Tiers 1-7 have 5 levels each; the top cog has 42 steps. Laff points come at top-cog levels 15, 20, 30, 40, 50.

---

## 6. Battle

`toontown/battle/BattleCalculatorAI.py` decides everything on the AI; clients only play the result.

### 6.1 Turn order

`toontown/battle/BattleCalculatorAI.py:1303`:

1. Doodle tricks
2. Fire (pink slips)
3. Toon-Up, trap, lure, sound, throw, squirt, drop
4. Cogs, in slot order

Within a track, lower gags go first. Up to 4 toons against 4 cogs. Choosing gags takes up to 20 s (`battle-input-timeout`, default in `toontown/toonbase/TTLocalizerEnglishProperty.py:9`).

### 6.2 Toon accuracy

Line 66. `chance = gag accuracy + track experience + defense + combo bonus`, capped at 95, against a roll of 0-99.

| Part | Value |
|---|---|
| Gag accuracy | Table 3.1 |
| Track experience | 0/10/20/30/40/50/60 by highest gag level in the track, best toon on that target; halved for Toon-Up |
| Defense | Minus the highest defense among the targets |
| Combo bonus | +20/40/60 for 1/2/3 earlier hits this round by *other* tracks on the same target |

Special cases:

- Trap, SOS cards and pink slips always hit.
- Toons using the same track on the same target share one roll.
- Lured cogs: everything but lure and drop always hits. Drop always misses when all targets are lured.
- A missed Toon-Up still heals 20% (line 543). Toon-Up is split between the targets.

### 6.3 Damage bonuses

| Bonus | Value |
|---|---|
| Combo: 2+ toons, same track, same target | +20% of combined damage, rounded up (line 817) |
| Knockback: throw or squirt on a lured cog | +50%, and the cog wakes (line 821) |
| Sound on a lured cog | Wakes it, no bonus |
| Lure onto a trapped cog | Trap damage; the trap's owner gets the experience |
| Two traps on one cog | Both are lost |

After its first round, a lured cog can also wake early each round. The chance depends on the lure's accuracy (line 1549).

### 6.4 Experience

Per hit: `gag level x multiplier`, only when the gag's level is not above the highest active cog's level, max 200 per track per battle. SOS cards and doodles give none.

| Place | Multiplier |
|---|---|
| Building or field office floor | 1, 1.5, 2, 2.5, 3 by floor |
| Factory | 2 (merits x4) |
| Mints: Coin / Dollar / Bullion | 2 / 2.5 / 3 |
| DA office | 1 + 0.5 per floor |
| Country clubs: front / middle / back | 2 / 2.5 / 3 |
| Boss battles | 1 + battle number |
| Invasion | x2, streets and buildings (not bosses) |
| More-XP holiday | Sets 2; does not stack with an invasion (`toontown/battle/DistributedBattleBaseAI.py:52`) |

Mostly lines 757-794 of `ToontownBattleGlobals.py`.

### 6.5 Cog attacks

- Each cog picks an attack by the "pick %" weights in 5.1.
- 75% of the time it targets a toon that has hurt it, weighted by damage dealt; otherwise a random toon (line 1084).
- Accuracy is the attack's own. The cog's general `acc` value is read but not used (line 1128). Group attacks roll per toon.

### 6.6 SOS cards

`toontown/toon/NPCToons.py`. HQ cards line 11593 (29), field office cards line 11709 (12). Up to 16 different cards.

| Effect | 5 stars | 4 stars | 3 stars |
|---|---|---|---|
| Toon-Up | Flippy 137 | Daffy Don 70 | Madam Chuckle 45 |
| Trap (all cogs) | Clerk Clara 180 | Clerk Penny 70 | Clerk Will 50 |
| Lure | Lil Oldman | | Stinky Ned, Nancy Gas |
| Sound | Moe Zart 80 | Sid Sonata 50 | Barbara Seville 40 |
| Drop | Barnacle Bessie 170 | Franz Neckvein 100 | Clumsy Ned 60 |
| Cogs miss | | Mr. Freeze, Flim Flam, Julius Wheezer | |
| Toons hit | | Soggy Nell, Sticky Lou, Soggy Bottom | |
| Restock gags | Professor Pete (all) | | One track each: Professor Guffaw, Clerk Ray, Doctor Drift, Baker Bridget, Melody Wavers, Sofie Squirt, Shelly Seaweed |

Field office cards have 0, 1 or 2 stars: Toon-Up 10/20/30, sound 10/20/30, drop 20/35/50, and three lures.

### 6.7 Boss rewards

| Reward | From | Effect |
|---|---|---|
| SOS card | VP | Above |
| Unite | CFO | `toontown/chat/ResistanceChat.py`. Radius 30. Toon-Up 10/20/40/80/full, beans 100/200/350/600, or restock one track or all |
| Cog summons | CJ (`toontown/suit/DistributedLawbotBossAI.py:653`) | Single cog (70%), building (27%), invasion (3%) |
| Pink slip | CEO, difficulty + 1 (`toontown/suit/DistributedBossbotBossAI.py:593`) | Fires a cog outright, v2.0 included (`toontown/battle/BattleCalculatorAI.py:503`) |

---

## 7. Cog HQs, bosses, field offices

### 7.1 Facilities

Constants: `toontown/toonbase/ToontownGlobals.py:260-306`, laff minimums line 1477.

| Facility | Laff needed | Layout | Cog levels: normal / skelecog / boss | Reward |
|---|---|---|---|---|
| Sellbot factory, front / side | 0 / 31 | One factory, two entrances | Most 2-7, foreman 9 (skelecog) | A Sellbot suit part, merits x4 |
| Coin / Dollar / Bullion Mint | 0 / 66 / 71 | 20 floors each, one picked at random; 4 / 6 / 8 battles | 10 / 11 / 12 | 8 / 14 / 20 Cogbucks |
| DA offices A / B / C / D | 0 / 81 / 86 / 96 | 3 layouts each | 10 / 11 / 12 | 75 / 150 / 225 / 300 notices |
| Country clubs, front / middle / back | 0 / 101 / 106 | 3 layouts each | 11 / 12 / 12 | 8 / 14 / 20 Stock Options |

Up to 4 toons enter a facility, 8 enter a boss elevator. For testing, the AI honours bulletin-board overrides such as `mintFloor-<doId>` and `StageId-<doId>`.

### 7.2 The four bosses

Shared logic is in `toontown/suit/DistributedBossCogAI.py`: up to 8 toons, split at random into two groups of 4, then Elevator, Introduction, battles, Victory, Reward, Epilogue. Invasions do not change boss cogs.

| Boss | File | Rounds | Boss health |
|---|---|---|---|
| VP (Sellbot) | `DistributedSellbotBossAI.py` | 1 Cogs. 2 Skelecogs. 3 Pies: get pies from the caged toon, hit the VP while he is stunned | 100 |
| CFO (Cashbot) | `DistributedCashbotBossAI.py` | 1 Cogs and skelecogs together. 2 Cranes: drop safes and goons on him | 500 |
| CJ (Lawbot) | `DistributedLawbotBossAI.py` | 1 Cogs. 2 Cannons: seat toon jurors. 3 Evidence against the scale | 2700, starts at 1350 |
| CEO (Bossbot) | `DistributedBossbotBossAI.py` | 1 v2.0 waiters. 2 Serve food, 300 s. 3 Diners not fed enough, as v2.0 cogs, plus 2 level 12 cogs. 4 Golf balls and seltzer | 500 |

The CFO's crane round is called `BattleThree` in code; there is no `BattleTwo`.

**VP.** Strafes every 9 s. Hitting another toon with a pie heals it 1 laff (2 in the nerfed version). The reward is an SOS card, 3-5 stars. A nerfed version (`SELLBOT_NERF_HOLIDAY`) halves his attacks and uses weaker cogs.

**CFO.** A hit of 15 or more stuns him. He wears a safe as a helmet; the interval shrinks from 45 s to 15 s as the fight goes on.

**CJ.** Toons lose if the scale reaches 0. Each juror above or below 8 moves the start by 68. Difficulty comes from the group's average promotions and picks a row of `LawbotBossDifficultySettings` (line 1215): ammo 38 down to 22, gavels 4 to 8, lawyers 8 to 10.

**CEO.** Difficulty rows (line 1558) set tables, diners per table and diner levels. Golf balls slow him; seltzer does the damage, doubled by the server. Overtime at 1200 s, hard stop at 1800 s.

Damage to toons, all bosses (line 637): electric fence 1, swat 5, area attack 10, front attack 3, gear throw 3, strafe 2, move attack 20, gavel stomp 20, lawyer 5, golf 15.

### 7.3 Field offices (cogdominiums)

`toontown/cogdominium/DistributedCogdoInteriorAI.py`.

| | Sellbot | Lawbot |
|---|---|---|
| Game | Maze | Flying |
| After the game | Straight to the boss floor | Barrel room (30 s), battle, then the next floor |
| Reward | 0, 1 or 2 star SOS card, by difficulty | Emblems, by hood and memos collected |

- The maze runs 240 s, 60 s to finish once the exit opens. 256 memos; the exit opens at 153.
- With `want-cogdo-maze-no-sad` (on by default) failing leaves a toon at 1 laff at worst.
- The Boardroom and Crane games are only reachable through the `cogdo-game` setting. The Boardroom is a timer with no game; the Crane game is partial.
- Field offices give no ToonTask credit (`QuestManagerAI.toonKilledCogdo` is empty).

### 7.4 Boss cog pools

Rows 9-16 of `SuitBuildingInfo`. The pool is the total of cog levels spent.

| Row | Used for | Levels | Pool |
|---|---|---|---|
| 9 / 10 | VP cogs / skelecogs | 1-12 / 8-12 | 67 / 100 |
| 11 / 12 | CFO cogs / skelecogs | 1-12 / 8-12 | 100 / 150 |
| 13 | CJ cogs | 8-12 | 275 |
| 14 | CEO waiters, v2.0 | 9-12 | 206 |
| 15 / 16 | Nerfed VP cogs / skelecogs | 1-5 / 4-5 | 33 / 50 |

---

## 8. Playgrounds, minigames, activities

### 8.1 Playgrounds

Standing in a playground heals 1 laff every 30 s (`SafeZoneManagerAI`). Treasures (`toontown/safezone/*TreasurePlannerAI.py`):

| Playground | Heal | Every (s) | Max out | Character |
|---|---|---|---|---|
| Toontown Central | 3 | 20 | 5 | Mickey |
| Moonlight Dock | 10 | 20 | 2 | Donald (boat) |
| Blossom Gardens | 10 | 15 | 2 | Daisy |
| Melodyland | 10 | 20 | 2 | Minnie |
| The Brrrgh | 12 | 20 | 2 | Pluto |
| Dreamland | 12 | 20 | 2 | Donald |
| Acorn Acres | 3 | 20 | 5 | Chip and Dale |
| Estate | 2 | 15 | 3 | |
| Toontown Speedway | | | | Goofy |

Treasure healing doubles during `VALENTINES_DAY`.

### 8.2 Trolley games

`toontown/toonbase/ToontownGlobals.py:339-394`, chosen by `toontown/minigame/MinigameCreatorAI.py`.

| ID | Constant name | Players in the matrix | | ID | Constant name | Players in the matrix |
|---|---|---|---|---|---|---|
| 1 | Race | 3-4 | | 9 | Diving | 1-4 |
| 2 | Cannon | 1-4 | | 10 | Target | 1-4 |
| 3 | Tag | 2-4 | | 11 | Pairing | 1-4 |
| 4 | Pattern (Matching Minnie) | 2-4 | | 12 | Vine | 1-4 |
| 5 | Ring | 1-4 | | 13 | Ice | 2-4 |
| 6 | Maze | 1-4 | | 14 | Cog Thief | 1-4 |
| 7 | Tug of War | 1-4 | | 15 | 2D (Toon platformer) | 1-4 |
| 8 | Catch | 1-4 | | 16 | Photo | not listed |

ID 100 is Trolley Tracks, used only by the multi-round "metagame".

- With `want-all-minigames` on (the default) and more than one player, the matrix is skipped and any game can come up, including Photo.
- The same game never comes twice in a row. IDs 13-16 were flagged as new and get 4x weight inside their release window (2008 dates).
- Points become beans, multiplied by 1.0 (Toontown Central) to 1.5 (Dreamland), capped at 255 a game. Holiday: x2.
- Force a game with `minigame-id` in the prc (there is no magic word for it).

Acorn Acres picnic games (checkers, Chinese checkers, Find Four) are off unless `want-game-tables` is set.

---

## 9. Holidays, chat, magic words

### 9.1 Holidays

IDs: `toontown/toonbase/ToontownGlobals.py:864-986`. Logic: `toontown/ai/HolidayManagerAI.py`, `NewsManagerAI.py`.

| What | Really starts? |
|---|---|
| Prop buffs (hydrants, mailboxes, trash cans) | Yes, always on |
| Monday Grand Prix | Yes, weekly |
| Wednesday fish bingo | Starts, but the bingo manager is a stub |
| Silly Saturday | Yes; alternates bingo and Grand Prix every 2 h |
| Yearly events (Halloween, winter, Valentines, July 4, April Toons and others) | **No.** They are only sent to the calendar page |
| Anything in `active-holidays`, or `~StartHoliday <id>` | Yes |

Holiday effects that the server code does use: character costumes, circuit racing, jellybean trolley, fishing and party days, VP nerf, Valentine's treasures. The Black Cat, green toon, caroling and trick-or-treat target classes are stubs. IDs 53 and 54 are each shared by two holidays.

### 9.2 SpeedChat and typed chat

- The menu is a nested list in `toontown/chat/TTChatInputSpeedChat.py:20`: Hello, Bye, Happy, Sad, Friendly, Sorry, Stinky, Places, ToonTasks, Battle, Gag Shop. At run time the emotes, custom phrases, unites and pet tricks are added (line 412). Event menus (golf, kart, factory, CFO, field office, holidays) are switched in by zone.
- Phrase IDs map to text in `otp/otpbase/OTPLocalizerEnglish.py`. There are 424 custom phrases (line 2266) and 25 emotes (line 430).
- Typed chat goes to `TTOffChatManagerUD`, which stars out words missing from the whitelist when `want-whitelist` is true. It is **false in `dev.prc`**, true in `prod.prc`. Whispers between true friends skip the filter.
- `~` starts a magic word. With `exec-chat true` (dev), `>` in chat runs Python on the client.

### 9.3 Magic words

114 commands in `toontown/spellbook/MagicWordIndex.py`. `~word` affects you, `~~word` the last toon you clicked, `~~~word` both. Names ignore case and most have short aliases. The Shtikerbook has a page listing them (`toontown/shtiker/WordPage.py`). `config/spellbook.json` sets the access level per word.

| Goal | Commands |
|---|---|
| Max out a toon | `MaxToon`; `SetHP n`, `SetMaxHP n` (15-137), `SetInventory`, `SetTracks`, `SetExp`, `TrackBonus` |
| Cheat in battle | `ToggleImmortal`, `ToggleUnlimitedGags`, `ToggleInstaKill`, `ToggleGod`, `SkipMovie` |
| Move | `Teleport`, `ToggleRun`, `SetSpeed n`, `SetPos`, `GetPos`, `GetZone`, `ToggleOobe`, `ToggleCollisionsOff` |
| Spawn cogs | `SpawnCog <code> [level]` (streets), `SpawnBuilding <code>`, `SpawnFO <s or l> [difficulty]`, `FreeBldg` |
| Invasion | `SpawnInvasion start <code> [count] [skelecog]`, `SpawnInvasion stop` |
| Bosses | `SkipVP`, `SkipCFO`, `SkipCJ`, `SkipCEO`, `HitCFO`, `StunVP`, `FillJury`, `FeedDiners`, `DisableGoons` |
| Field offices | `EndMaze`, `EndFlying`, `RevealMap` |
| Cog suits | `SetCogSuit`, `Merits`, `SetPinkSlips`, `SetUnites`, `SetSos`, `RestockSummons` |
| ToonTasks | `QuestTier n`, `SetQP`, `SetTaskCarryLimit` |
| Money | `SetBeans`, `SetMaxBeans`, `SetTickets`, `SetEmblems` |
| Activities | `Catalog`, `InstaDelivery`, `SetFishingRod`, `MaxGarden`, `GrowFlowers`, `GrowTrees`, `MaxDoodle`, `WinGame`, `AbortGame`, `CreateParty` |
| Events | `StartHoliday <id>`, `EndHoliday <id>` |
| Debug | `ToggleFPS`, `ToggleWire`, `GetAccess` |

`<code>` is the cog code from section 5 (for example `tbc`). A quick test loop: `~MaxToon`, `~Teleport`, then `~SpawnCog tbc 12`.

---

## 10. Config

Loaded as `general.prc` plus `dev.prc` or `prod.prc`. The code reads 533 keys and the prc files set only 31 of them; the rest use defaults in the code.

**Set in the files**

| Key | Value | File |
|---|---|---|
| `want-gardening`, `want-cogdominiums`, `want-emblems` | true | general |
| `server-data-folder` | `backups/` | general |
| `ttoff-specific-login` | true (reads `TTOFF_LOGIN_TOKEN`) | general |
| `inactivity-timeout` | 180 | general |
| `want-news-page`, `want-news-tab` | false | general |
| `server-version` | `tto-dev` / placeholder `SERVER_VERSION` | dev / prod |
| `exec-chat` | true / false | dev / prod |
| `want-whitelist` | false / true | dev / prod |
| `audio-library-name` | `p3openal_audio` / `null` | dev / prod |
| `want-rpc-server`, `rpc-server-endpoint` | false, `http://0.0.0.0:1337/` | dev |
| `want-parties-mysql`, `want-code-redemption-mysql` | false | dev |
| `vfs-mount` | `resources/phase_*` folders / `phase_*.mf` files | dev / prod |

`server-version` must match `version` in `astrond.yml`. `prod.prc` sets audio to `null`, so a client run with it has no sound.

**Useful keys not in any file**

| Key | Default | Effect |
|---|---|---|
| `force-tutorial` | on | Send new toons to the tutorial |
| `active-holidays` | empty | Holidays to start at boot |
| `minigame-id` | 0 | Always play this trolley game |
| `want-all-minigames` | on | Ignore the player-count matrix |
| `suit-type`, `suit-count`, `suits-only-in-hood` | off | Control street cogs |
| `cogdo-pop-factor`, `cogdo-ratio` | 1.5, 0.5 | Field office frequency |
| `invasion-time-per-suit` | 1.2 | Invasion length per cog |
| `toons-always-hit`, `toons-always-miss`, `suits-always-hit`, `suits-always-miss`, `immortal-suits` | off | Fixed battle outcomes |
| `prop-and-organic-bonus-stack` | off | Stack +10% bonuses |
| `max-sos-cards` | 16 | Calls per SOS card won from the VP: 1 if set to 8, otherwise 2. Card slots come from the toon's `maxNPCFriends` |
| `overtime-one-time`, `battle-four-duration` | 1200, 1800 | CEO timers |
| `cogdo-game` | empty | Force a field office game |
| `want-instant-delivery` | off | Skip catalog waits |
| `air-pet-cache`, `accountdb-local-file` | paths | Data locations |
| `tt-parties-db-*`, `tt-code-db-*` | localhost:3306, password `change_me` | MySQL logins |

---

## 11. Fork differences and system status

`README.md` says this is "Toontown School House", based on a March 2019 fork of Toontown Offline v1.0.0.0 with Toontown Offline's own features removed except magic words. It says the project is inactive.

I had no stock Toontown source to compare with. The lists below come from the README, `TTOff*` class names and stub checks.

**Added by the fork or its parent**

- Magic words, their Shtikerbook page, and per-word access (`toontown/spellbook/`)
- Toon switches: immortal, unlimited gags, insta-kill, run, magic clothing and accessories (`tto.dc:1155-1162`)
- `TTOffFriendsManager`, `TTOffChatManager`, `TTGameServicesManager` in place of Disney's services
- JSON storage for parties and codes, so MySQL is optional
- Python versions of `libotp` and `libtoontown`
- Development login with no password

**Present but not working (empty or trivial server classes)**

| System | Class |
|---|---|
| Fish bingo | `DistributedPondBingoManagerAI` |
| Silly Meter and its phase events | `DistributedSillyMeterMgrAI`, `DistributedPhaseEventMgrAI` |
| Black Cat, green toon effects | `DistributedBlackCatMgrAI`, `DistributedGreenToonEffectMgrAI` |
| Trick-or-treat, caroling, scavenger hunt | `DistributedTrickOrTreatTargetAI`, `DistributedWinterCarolingTargetAI`, `DistributedScavengerHuntTargetAI` |
| Fireworks cannon | `DistributedFireworksCannonAI` |
| Mail | `DistributedMailManager` AI and UD |
| Player friends across games, Switchboard | `PlayerFriendsManagerUD`, `TTSpeedchatRelayUD` |
| Central logging | `CentralLoggerAI`, `CentralLoggerUD` |
| In-game news server side | `DistributedInGameNewsMgrUD` |
| Name approval | No code sets `APPROVED` |
| Random invasions, yearly holidays | No scheduler |
| Tasks for CJ, CEO, DA offices, clubs, field offices | Empty hooks |

A script compared DC classes with their Python versions: on the AI side 268 have real code, 28 are trivial and 25 are empty subclasses. Many of the 25 are fine as they are (character costumes, treasures, doors).

**Not verified**

- Differences from a stock 2013 source, beyond the evidence named above.
- Anything at run time. The bugs in section 12 come from reading only, the invasion counter included.
- Whether the Python 3 port changes results beyond the cases in 12.2.
- Whether every phase file and model the code asks for exists in `resources/`. I only counted DNA files.
- The minigame constants' in-game titles; table 8.2 uses the code names.

---

## 12. Modernization notes

As of the snapshot, mid-port. Section 13 says which of these the live tree has already fixed.

### 12.1 Fix first

| Problem | Where | Effect |
|---|---|---|
| Login accepts any token and makes everyone a developer | `otp/uberdog/GameServicesManagerUD.py:48`, `:676` | Never expose this server to the internet |
| `SetAccessLevel` needs only `USER` access and allows up to 800 | `toontown/spellbook/MagicWordIndex.py:2382` | Harmless today only because it is broken: it calls `b_setAccessLevel`, which no class in the repo defines, so it raises `AttributeError`. If you add that method, raise the access level first, or any user could promote a lower-ranked toon above themselves |
| Clothing fields have no access check | `toontown/toon/DistributedToonAI.py:4417-4429` | Any client can set its own DNA and accessories |
| Bad boss damage is logged but still applied | `toontown/suit/DistributedSellbotBossAI.py:78`, `toontown/suit/DistributedLawbotBossAI.py:84`, `toontown/suit/DistributedBossbotBossAI.py:467` | A modified client can kill the VP in one hit |
| `healBoss` does not check that the sender is in the fight | `toontown/suit/DistributedLawbotBossAI.py:103` | Outsiders can heal the CJ |
| `exec-chat` runs typed Python | `otp/chat/ChatInputTyped.py:137` | Keep it off outside development |
| RPC server imports `asyncore` and `asynchat` | `otp/rpc/RPCServer.py:9` | Both were removed in Python 3.12. UberDOG will fail to start if `want-rpc-server` is on, unless a backport is installed. It also binds 0.0.0.0, with a password only if one is in the URL |
| `pdb.set_trace()` in server code | `toontown/battle/BattleCalculatorAI.py:1396`, `toontown/suit/DistributedBossbotBossAI.py:663` | If reached, the whole district freezes |

`pdb` calls also remain in client files, including `toontown/toon/LocalToon.py:1546`, `toontown/safezone/GSPlayground.py:81` and `toontown/racing/DistributedRace.py:537`.

### 12.2 Python 3 behaviour changes

| Pattern | Where | Notes |
|---|---|---|
| `string.find(...)` on the module | 7 places, including `toontown/ai/ToontownAIRepository.py:475`, `otp/chat/ChatManager.py:27` | Raises `AttributeError`: party gates, race pads, chat. Fixed in the live tree (section 13) |
| `round()` now rounds halves to even | `toontown/coghq/PromotionManagerAI.py:46` | Merits change at levels 1, 5 and 9: 0, 2 and 4 instead of 1, 3 and 5. Use `int(x + 0.5)`. Not fixed |
| `round()` elsewhere | `toontown/minigame/DistributedCatchGameAI.py:51`, `toontown/minigame/DistributedPairingGameAI.py:84`, `toontown/cogdominium/DistCogdoMazeGameAI.py:283` | Same effect, smaller |
| `/` now gives a float | `toontown/estate/GardenGlobals.py:45`, `toontown/battle/BattleCalculatorAI.py:562` | Watering power and split Toon-Up can become fractions; check whether `//` was meant |
| `__getslice__`, `__setslice__`, `__delslice__` | `toontown/catalog/CatalogItemList.py:189` | Python 3 never calls them, so a slice returns a plain list instead of a `CatalogItemList` |
| `eval` and `exec` | 40 and 19 uses | Mostly level specs and chat; replace the level-spec ones with real imports |
| `types.InstanceType`, `types.UnboundMethodType` | `otp/otpbase/PythonUtil.py:372`, also lines 407, 462, 567, 570, 2896, 2905 | Do not exist in Python 3; these debug helpers raise `AttributeError` when called |
| Bytes and text | `base64`, `pickle`, datagram blobs | The port is fixing these one at a time; expect more |

I found no leftover `has_key`, `iteritems`, `xrange` or `print` statements. The remaining `cmp()` calls use local replacements. All 1907 files parse on Python 3.14.

### 12.3 Logic bugs found while reading

| Bug | Where |
|---|---|
| Invasion counter is not reset at the start, so invasions may end early | `toontown/suit/SuitInvasionManagerAI.py:20` |
| Undefined `t` in `__clearLuredSuitsByAttack` when a target is given | `toontown/battle/BattleCalculatorAI.py:980` |
| Key typo `hasRevies`, so the revive flag is never set in reward data | `toontown/battle/BattleExperienceAI.py:113` |
| CEO `getHoodId` returns Lawbot HQ | `toontown/suit/DistributedBossbotBossAI.py:93` |
| Fishing and golf laff ignore the 137 cap | `toontown/fishing/FishManagerAI.py:97`, `toontown/golf/DistributedGolfCourseAI.py:798` |
| Bank deposit compares the jar with the bank's maximum, so beans over the limit are lost | `toontown/estate/DistributedBankAI.py:53` |
| Bank withdrawal does not check the jar limit, so a modified client can overfill the jar | `toontown/estate/DistributedBankAI.py:45` |
| `trees-grow-rate` is read as a boolean with default 2 | `toontown/estate/DistributedGagTreeAI.py:16` |
| Target list is changed while looping over it, and a `return` is missing after "no access" | `toontown/spellbook/TTOffMagicWordManagerAI.py` |
| An unknown magic word raises `KeyError` on the AI | same file |
| `bool` arguments treat the text "False" as true | same file |
| Moderator and creative-team ranks are swapped between two tables | `otp/otpbase/OTPGlobals.py:359` and `:383` |
| Lawbot lobby reads `want-boarding-parties`; everything else reads `want-boarding-groups` | `toontown/hood/LawbotHQDataAI.py:68` |
| If a garden file cannot be read, for any reason, it is replaced at once with an empty garden | `toontown/estate/GardenManagerAI.py:53` |

### 12.4 Fragile design

- **Storage is split** between Astron YAML, several JSON folders, a `dbm` file and optional MySQL. Moving it all into one database (Astron supports others) is the biggest reliability win.
- **DC file and class pairs.** Any field change must be made in `tto.dc`, the client class and the AI/UD class together. A test that loads the DC file and checks each method exists would catch most mistakes.
- **Star imports and globals.** 2481 `import *` lines, plus `base`, `simbase` and `config` as builtins. This hides missing names until a line runs. Adding `ruff` or `pyflakes` early pays off.
- **375 bare `except:`** clauses hide errors, which is risky during a port.
- **The engine shim.** The live tree now has `otp/distributed/AstronSupport.py`. It makes OpenToontown's Panda3D speak Astron by swapping message numbers and replacing methods on compiled engine classes through `ctypes` and `DtoolClassDict`. It is tightly bound to one engine build, so pin that build.
- **Old web addresses.** `otp/ai/BanManagerAI.py:8` still points to a Disney ban URL and `do-actual-ban` defaults to on. Remove or stub it.
- **Hard dates.** `MaxPlannedYear = 2030` for parties; minigame release dates from 2008.
- **No automated tests** for game rules were found. `BattleCalculatorAI.py`, `Quests.py` and the promotion code are mostly data and arithmetic, so they are good first targets.

### 12.5 Suggested order

1. Finish the port, with a smoke test: log in, make a toon, one street battle, one building, one trolley game, one boss.
2. Add linting and tests for battle math, merits and quests, using the tables in this file as expected values.
3. Fix 12.1 before anyone else connects.
4. Unify storage.
5. Then replace or finish the stubbed systems, or change the engine.

---

## 13. Files changed after the snapshot

Compared with the live tree at 8:32:10 PM on 2026-12-25: 18 files changed, 1 new, none removed. No game numbers changed, only port fixes. Line numbers in the longer files may be off by one or more.

| File | Change |
|---|---|
| `otp/distributed/AstronSupport.py` (new), `otp/__init__.py`, `toontown/__init__.py` | Makes the engine speak Astron; loaded by both packages |
| `toontown/distributed/ToontownInternalRepository.py` | Channel range set-up, own handling of field updates |
| `otp/chat/ChatGlobals.py`, `otp/chat/ChatManager.py`, `toontown/ai/ToontownAIRepository.py`, `toontown/hood/GZHoodDataAI.py`, `toontown/hood/OZHoodDataAI.py` | `string.find` replaced |
| `otp/uberdog/GameServicesManagerUD.py` | Login clean-up message sent as bytes |
| `toontown/estate/DistributedFurnitureManagerAI.py`, `toontown/rpc/AwardManagerUD.py`, `toontown/uberdog/DistributedPartyManagerUD.py`, `toontown/uberdog/PartyAvatarUD.py` | base64 fixes |
| `toontown/uberdog/ScavengerHuntDataStore.py` | `cPickle` replaced by `pickle` |
| `toontown/coghq/CogHQExterior.py`, `toontown/coghq/FactoryExterior.py` | Zone names read from the group itself |
| `toontown/char/CharDNA.py` | Typo `sgi` fixed to `dgi` |
| `toontown/uberdog/DataStore.py` | Bytes mode, `dbm` and `maketrans` fixes |

**One of these edits looks broken.** Line 83 of `toontown/uberdog/DataStore.py` now reads `outfile = outfile = open(self.filepath, 'wb').dump(self.data, outfile)`. A file object has no `dump`; the original two lines were `outfile = open(...)` and `pickle.dump(self.data, outfile)`. It only runs when `want-ds-anydbm` is off (default on), so it will not show up in normal play.

## 14. The fun update (2026-12-27)

This changes statements above, mainly in 2.2, 2.7, 4, 5.2 to 5.5, 7, 9.1 and 11.

- `toontown/toonbase/GameBalance.py` holds every number of this update. The server and the game both read it.
- `ai/TownEventsAI.py` starts random invasions and the dated holidays (Toontown Time, US Pacific).
- Fish Bingo (`fishing/DistributedPondBingoManagerAI.py`) and the Silly Meter (`ai/DistributedSillyMeterMgrAI.py`, `ai/DistributedPhaseEventMgrAI.py`) have server code now.
- Tasks: large Dreamland amounts are cut by `GameBalance.cutTask`; there are tasks for the C.J., the C.E.O. and field offices. Boss and rescue tasks are counted, which they never were before.
- Small groups: `buildingGroup` and `bossGroup` in `GameBalance.py`.
- Fight speed: `battle/Movie.py` plays the movies faster for that player only. The server waits until everybody is done, so mixed speeds stay in step.
- Bot Toons are `DistributedToonAI` objects without an account. Players get them as an ordinary `DistributedToon`. Test with `getattr(toon, 'isBot', False)`. `air.actingAs(doId)` lets a bot use code that asks who sent a message.
  - `ai/BotToonsAI.py` decides who comes, where and when. Each area has its own 300 characters with more laff and gags the later the area comes. The chosen level and who met whom are in `backups/bot-toons.json`.
  - `toon/BotToonAI.py` is the body of one bot (running, turning, jumping, talking). `toon/BotMindAI.py` is what it wants, written as generators that run a little each tick (`BotTimeAI.py` has the waiting). `battle/BotFighterAI.py` picks gags, on streets and in buildings.
  - `toon/BotBuildingAI.py`: bots ride the elevator of a Cog building with a player and fight floor by floor. They never start a building on their own, and they stay out of field offices.
  - `ai/BotFriendsAI.py`: a bot says yes when a player wants to be friends. Friends are online about 72% of the time in slots of 40 minutes, wait in the quiet zone while they are not around, answer whispers, come when they are called (whisper, "Help!", the SOS button in a fight), can be visited, go along to the next street, and gain 1 Laff for every 2 fights won together (at most `BOT_FRIEND_GROWS`). A bot always has the same number: `BOT_FIRST_ID` (90000000, below the numbers of the database) plus its place in the cast. The district owns the bot objects, so messages for an owner reach `BotToonAI`. The friends list goes through the UberDOG with the messages `botFriends`, `botFriendsFound` and `botFriendTold`.
  - `toon/BotPlaygroundAI.py`: healing up, treasures, fishing (half of the spots stay free), Gag Shop, sitting around.
  - `toon/BotTrolleyAI.py` and `toon/BotGamesAI.py`: they fill empty trolley seats and play every trolley game, each bot with its own skill. The plan of a game is a generator in `GAMES`; `Player` holds what all of them need.
  - `toon/BotMoreGamesAI.py`: the maze, diving, the slingshot, the vines, Cog Thief, photos, and the board of Trolley Tracks. `toon/BotTwoDGameAI.py`: the platform game, for which the server builds the level like the player's game does, and works out jumps, falls and hits by itself.
  - `toon/BotHeadquartersAI.py`: they walk around the Cog HQs, ride along into the factory, the mints, the offices and the golf courses, run after the player there (`Trail` repeats the player's own way, because the server does not know the walls), fight in every room, and come out with the player.
  - `toon/BotBossAI.py`: they ride along to all four bosses, one class for each (`VicePresident`, `ChiefFinancialOfficer`, `ChiefJustice`, `ChiefExecutiveOfficer`), one method for each state of the boss (`inBattleOne` and so on). They do at most half of the damage (`SHARE`) and never the last hit. In a boss elevator they leave three seats for players, in the small ones one.
  - `toon/BotCraneAI.py`: bots at the CFO's cranes. A player's game does the physics of the crane it works, so for bots the server does it: a magnet on a cable, throws that must hit the head, goons and safes. At most two bots work cranes, only when more cranes are free than there are players on foot, and they get off when a player comes over. The rules in `ChiefFinancialOfficer` for damage hold here, too.
  - `toon/BotGroupAI.py`: Boarding Groups. A bot that has nothing to do says yes, stays near the leader, boards when the leader does, and goes along when the leader presses Go. It leaves after 10 minutes in a group that goes nowhere. The hooks are in `building/DistributedBoardingPartyAI.py`.
  - `ai/StreetMap.py` finds ways. `ai/streetmaps/<zone>.json` holds every open spot of a street or playground with its height and zone (2 ft apart), its doors, tunnels and trolley seats, made by walking the client's collision shapes. A place needs such a map before it can go into `BOT_STREETS` or `BOT_PLAYGROUNDS`.
  - During an invasion more of them come out and more of them fight (`BOT_INVASION`).
