"""Hand-curated facts for Open West Whiteland. Every figure here cites a public source.
Edit this file, then run tools/build.py."""

OFFICIAL = 'https://www.westwhiteland.org'
def O(path): return OFFICIAL + path

# ------------------------------------------------------------------ services (resident tasks)
# (task, one-line plain-language description, official link, keywords)
SERVICES = [
 ('Trash, recycling & yard waste', 'trash', [
   ('Find out how trash pickup works', 'Township bags only: West Whiteland uses Pay-As-You-Throw, so trash goes out in official township bags.', O('/186/Pay-As-You-Throw-Program'), 'garbage payt bags'),
   ('Buy township trash bags', 'Where the official bags are sold.', O('/187/Where-to-Buy-Township-Trash-Bags'), 'garbage bags store'),
   ('Check what can be recycled', 'What goes in the bin and what doesn’t.', O('/188/Recycling-Guidelines'), 'recycle bin plastic glass'),
   ('Get rid of yard debris and leaves', 'Yard waste pickup and drop-off rules.', O('/190/Yard-Debris'), 'leaves branches yard waste'),
   ('Schedule a bulk item pickup', 'Furniture, appliances and other large items.', O('/184/Bulk-Items'), 'couch furniture appliance'),
   ('Drop off electronics, batteries or hazardous waste', 'Computers, TVs, batteries, paint and chemicals.', O('/311/Household-Hazardous-Waste'), 'electronics tv battery paint chemicals'),
   ('Report a missed pickup', 'Trash, recycling or yard waste wasn’t collected.', O('/537/Missed-Trash-Recycling-or-Yard-Waste-Pic'), 'missed pickup'),
 ]),
 ('Bills, taxes & payments', 'bills', [
   ('Pay a bill online', 'Sewer, trash, permits and other township payments.', O('/313/Online-Payments'), 'pay online credit card'),
   ('Understand your sewer, trash & recycling bill', 'How residential billing works.', O('/305/Residential-Sewer-Trash-Recycling-Billin'), 'sewer bill quarterly'),
   ('Pay real estate tax', 'How to pay the township share of your property tax.', O('/371/How-to-Pay-Your-Township-Real-Estate-Tax'), 'property tax real estate'),
   ('Get a sewer/trash certification for a home sale', 'Needed at settlement or refinance; allow about two weeks.', O('/477/SewerTrashRecycling-Certification'), 'settlement sale refinance certification'),
   ('See the fee schedule', 'What the township charges for services and permits.', O('/419/Current-Fee-Schedule'), 'fees cost'),
 ]),
 ('Permits, zoning & building', 'permits', [
   ('Apply for a building or construction permit', 'Decks, additions, renovations, sheds and more.', O('/152/Construction-Permit-Applications'), 'deck addition shed fence pool renovation'),
   ('Apply for a stormwater / grading permit', 'Required when you move earth or add hard surfaces.', O('/502/StormwaterGrading-Permit-Application'), 'grading stormwater drainage'),
   ('Get a driveway or street occupancy permit', 'Work in or next to a township road.', O('/268/Driveway-Street-Occupancy-Permits'), 'driveway dumpster road'),
   ('Learn the permitting process', 'Steps from application to final inspection.', O('/453/Permitting-Process'), 'how permit works'),
   ('Look up zoning for a property', 'Zoning districts and what they allow.', O('/407/Zoning-Information'), 'zoning district map'),
   ('Read the township code', 'All township ordinances, searchable (eCode360).', 'https://ecode360.com/WE2141', 'ordinance law code'),
   ('Submit a development application', 'For subdivision and land development.', O('/249/Submitting-an-Application-for-Developmen'), 'subdivision land development developer'),
   ('Schedule a rental property inspection', 'Required for residential rentals.', O('/312/Inspections---Residential-Rental-Propert'), 'rental landlord inspection'),
   ('Register a sign', 'Sign permits and rules.', O('/488/Signage'), 'sign business'),
 ]),
 ('Roads, sewer & stormwater', 'works', [
   ('Report a problem', 'Potholes, streetlights, drainage, parks — track it online.', O('/RequestTracker.aspx'), 'pothole streetlight request tracker'),
   ('Report a problem on a road', 'Township roads only; state roads go to PennDOT.', O('/538/Problem-on-a-Roadway'), 'pothole road'),
   ('Report a sewage blockage', 'What to do if your sewer line backs up.', O('/266/Sewage-Blockage'), 'sewer backup'),
   ('Learn about stormwater management', 'The township’s stormwater program and MS4 permit.', O('/179/Stormwater-Management'), 'flooding drainage ms4'),
   ('Read the snow removal plan', 'How and when township roads are plowed.', O('/341/Snow-Removal'), 'snow plow'),
   ('Mailbox damaged by a plow?', 'The township’s damaged mailbox policy.', O('/321/Damaged-Mailbox-Policy'), 'mailbox plow'),
   ('Report a dead animal on the road', 'Deceased animal removal.', O('/536/Deceased-Animal-Removal'), 'dead deer animal'),
 ]),
 ('Safety & police', 'safety', [
   ('Sign up for Code Red emergency alerts', 'Phone, text and email alerts from the township.', O('/294/Code-Red'), 'alerts emergency notification'),
   ('Contact the police department', 'Non-emergency information. In an emergency, call 911.', O('/162/Police-Department'), 'police'),
   ('Request an accident report', 'Copies of police accident reports.', O('/472/Accident-Report-Request'), 'crash report'),
   ('Request a vacation house check', 'Police checks on your home while you’re away.', O('/262/VacationResidence-Security-Check'), 'vacation'),
   ('Register a security camera', 'Help police find footage after an incident.', O('/473/Security-Camera-Registration'), 'camera doorbell'),
   ('Report a traffic problem', 'Speeding, unsafe intersections.', O('/484/Traffic-Complaint'), 'speeding traffic'),
   ('Dispose of old medication', 'Drop box in the police station lobby, weekdays 8–5.', O('/290/Medication-Disposal'), 'prescription drugs'),
   ('Get a child car seat checked', 'Free car seat inspections.', O('/265/Child-Safety-Seat-Inspections'), 'car seat'),
   ('Pipeline safety', 'Mariner East pipeline information and warning signs.', O('/301/Pipeline-Safety'), 'pipeline mariner gas leak'),
 ]),
 ('Parks & recreation', 'parks', [
   ('Find a park', 'Ten township parks, from Exton Park to Sunset Grove.', O('/230/Parks'), 'park playground'),
   ('Reserve a pavilion, field or meeting room', 'Book township facilities.', O('/247/Park-Room-Reservations'), 'pavilion field reserve'),
   ('Request a special event permit', 'Block parties, races, community events.', O('/352/Special-Event-Permit'), 'block party event'),
   ('Ride or walk the Chester Valley Trail', 'Trail map, trailheads and safety.', O('/296/Chester-Valley-Trail-CVT'), 'trail bike walk'),
   ('See events and programs', 'Concerts, Fall Fest, egg hunt, tree lighting.', O('/415/Events-Programs'), 'concert fall fest'),
 ]),
 ('Government & records', 'gov', [
   ('Make a Right-to-Know request', 'Ask for public records under Pennsylvania law.', O('/208/Open-Records---Right-to-Know-Requests'), 'records foia rtk'),
   ('Find agendas & minutes', 'Every board and commission meeting.', 'meetings.html', 'meeting agenda minutes'),
   ('Watch recorded meetings', 'Video of board and commission meetings.', O('/482/Recorded-Board-and-Commission-Meetings'), 'video recording youtube'),
   ('Find a staff member', 'Staff directory and phone numbers.', O('/429/Staff-Directory'), 'staff phone email directory'),
   ('Read township newsletters', 'Past and current newsletters.', O('/199/Township-Newsletters'), 'newsletter'),
   ('See bids & RFPs', 'Open solicitations for township work.', O('/288/Bids-RFPs'), 'bid rfp contract'),
   ('Apply for a township job', 'Current employment opportunities.', O('/135/Employment-Opportunities'), 'job employment'),
   ('Register to vote / voter services', 'Through Chester County Voter Services.', O('/527/Voter-Services'), 'vote election'),
   ('License your dog', 'Pennsylvania dog licenses through the county.', O('/526/Dog-Licensing'), 'dog license'),
   ('Register a business', 'Business registration with the township.', O('/522/Business-Registration'), 'business'),
 ]),
]

TOP_TASKS = [  # home page quick actions: (label, sub, link, icon)
 ('Report a problem', 'Potholes, lights, drainage', O('/RequestTracker.aspx'), 'flag'),
 ('Pay a bill', 'Sewer, trash, permits', O('/313/Online-Payments'), 'card'),
 ('Trash & recycling', 'Bags, pickup, recycling', 'services.html#trash', 'bin'),
 ('Get a permit', 'Build, grade, driveway', 'services.html#permits', 'doc'),
 ('Emergency alerts', 'Sign up for Code Red', O('/294/Code-Red'), 'bell'),
 ('Reserve a park', 'Pavilions, fields, rooms', O('/247/Park-Room-Reservations'), 'tree'),
 ('Public records', 'Right-to-Know request', O('/208/Open-Records---Right-to-Know-Requests'), 'folder'),
 ('Meetings', 'Agendas, minutes, video', 'meetings.html', 'calendar'),
]

# ------------------------------------------------------------------ budget (2026 preliminary, Nov 17 2025)
BUDGET_SRC = ('2026 Preliminary Budget (report generated Nov. 17, 2025)', O('/DocumentCenter/View/2878/2026-Preliminary-Budget'))
GF_REVENUE = [  # (name, 2024 actual, 2025 projection, 2026 budget)
 ('Earned income tax', 8194208, 8400000, 8736000),
 ('Real estate taxes', 3764475, 3906043, 3859753),
 ('Fees, licenses & permits', 1357449, 1594800, 1467700),
 ('Real estate transfer tax', 1146914, 1216000, 900000),
 ('Local services tax', 878923, 876000, 880000),
 ('Intergovernmental (state & federal)', 2334876, 834462, 834462),
 ('Investment income', 587569, 550000, 550000),
 ('Other (misc., programs, fines)', 637733, 283522, 248000),
]
GF_DEPTS = [  # department totals, general fund (2024 actual, 2025 projection, 2026 budget)
 ('Police', 7422531, 7748639, 8634456),
 ('Legislative / executive (incl. transfers to capital funds)', 892328, 1536301, 1916587),
 ('Debt service', 1221190, 1226611, 1220043),
 ('Fire & ambulance', 1165891, 1372240, 1176145),
 ('Highways (roads)', 1340603, 1123409, 1071117),
 ('Parks & recreation', 705367, 923356, 986654),
 ('Code administration (permits & inspections)', 874194, 1004881, 971084),
 ('Finance', 573490, 624153, 662364),
 ('Planning & zoning', 492763, 517263, 586965),
 ('Municipal building', 245923, 370000, 350500),
]
GF_TOTALS = {'revenue_2026': 17475915, 'expense_2026': 14897193, 'transfers_out_2026': 2678722, 'revenue_2024': 18902147, 'surplus_2024': 4067869}
OTHER_FUNDS = [  # (fund, 2026 budgeted spending, what it pays for)
 ('Sewer operating', 4769882, 'Treating and pumping wastewater; paid by sewer bills.'),
 ('Public service (capital projects)', 3989000, 'Roads, trails, parks and traffic projects — see the capital plan.'),
 ('Solid waste', 1790490, 'Trash, recycling and yard waste collection.'),
 ('Liquid fuels', 565300, 'State gas-tax money for road maintenance and rebuilding.'),
 ('Equipment replacement', 558510, 'Trucks, police cars and other equipment on a replacement schedule.'),
 ('Sewer construction', 379700, 'Sewer pipe and pump station rebuilds.'),
 ('Technology', 304315, 'Computers, software and network.'),
]

# ------------------------------------------------------------------ capital plan (from the same budget document)
# (project, category, total cost, funding notes, status, map key or None)
CAPITAL = [
 ('Comprehensive Plan update', 'Planning', 88000, 'In-kind state VPP grant ($50,000) + Public Services Fund', 'Underway — adoption expected spring/summer 2026', None),
 ('Exton Crossroads wayfinding signage manual', 'Planning', 54000, 'Seeking TCDI / VPP grant', 'Planned', None),
 ('Streetscapes & intersections plan (Rt 100 and Rt 30)', 'Planning', 200000, 'Seeking TCDI / DCED grant', 'Planned', None),
 ('Township-wide traffic signal compliance review', 'Planning', 42000, 'Seeking planning grant', 'New for 2026', None),
 ('Whiteland Crest connector trail to Exton station', 'Trails', 270000, 'Public Service Fund / grants', 'Planned', 'Exton station'),
 ('Ship Road couplet trail — CVT connector', 'Trails', 1100000, 'Seeking grant', 'Planned', None),
 ('Lincoln Highway to Commerce Drive trail', 'Trails', 2200000, 'Seeking grant / partnership', 'Planned', 'Township Building'),
 ('Whitford train station pedestrian access', 'Trails', 800000, 'Seeking PennDOT Multimodal grant', 'Planned', 'Whitford station'),
 ('Ship Rd & Lincoln Hwy intersection improvement', 'Roads', 329000, 'PennDOT Green Light-Go grant awarded 2024 ($263,000)', 'Funded', None),
 ('PA 100 traffic signal improvements (5 intersections)', 'Roads', 487050, 'Applied for Green Light-Go ($389,640)', 'Awaiting grant', None),
 ('Ship & Boot Roads realignment', 'Roads', 496800, 'Seeking grant / Public Service Fund', 'Planned', None),
 ('Whiteland Crest outlet connection', 'Roads', 814500, 'Applied for state LSA grant ($630,000)', 'Awaiting grant', None),
 ('Rockland Dr bus stop relocation', 'Roads', 465029, 'Applied for LSA grant', 'Awaiting grant', None),
 ('Bartlett Ave right-turn lane at Main Street at Exton', 'Roads', 240800, 'Seeking grant', 'Planned', 'Main Street at Exton'),
 ('Ship Rd Amtrak underpass low-bridge warning', 'Roads', 190000, 'Seeking grant', 'New for 2026', None),
 ('Whitford Rd Amtrak underpass low-bridge warning', 'Roads', 190000, 'Seeking grant', 'New for 2026', 'Whitford station'),
 ('Exton Park — Swedesford Rd recreation area', 'Parks', 2069696, 'County grants, DCNR LWCF ($500,000), Open Space Fund', 'Built; reimbursement pending', 'Exton Park'),
 ('Exton Park — tennis & pickleball courts', 'Parks', 800000, 'Public Service Fund ($550,000) + grant sought', 'Planned', 'Exton Park'),
 ('Exton Park — CVT connector trail', 'Parks', 1500000, 'Applied for DCNR and PennDOT TASA funds', 'Awaiting grant', 'Exton Park'),
 ('Exton Park — multi-use fields design (stage, restrooms, pavilion)', 'Parks', 1239281, 'DCNR grant ($600,000) + Open Space Fund', 'Design underway', 'Exton Park'),
 ('Exton Park — playground, pavilion, parking', 'Parks', 2122852, 'LWCF state grant awarded 2025 ($1,050,000) + Open Space Fund', 'Funded', 'Exton Park'),
 ('Exton Park — riparian buffer', 'Parks', 600000, 'As grants become available', 'Planned', 'Exton Park'),
 ('Boot Road Park improvements (lighting, pavilion, solar, EV charging)', 'Parks', 753000, 'Public Service Fund; LSA grant for solar', 'Phased', 'Boot Road Park'),
 ('Miller Park improvements (courts, lighting, boardwalk)', 'Parks', 357000, 'Public Service Fund', 'Phased', 'Albert C. Miller Park'),
 ('Burke Road Park — replace damaged bridge and more', 'Parks', 151500, 'Public Service Fund', 'Phased', 'Burke Road Park'),
 ('Banbury Park — playground replacement and more', 'Parks', 115000, 'Public Service Fund', 'Phased', 'Banbury Park'),
]

# ------------------------------------------------------------------ development tracker
DEV_SRC = ('2025 Planning & Zoning Annual Report', O('/DocumentCenter/View/2953/2025-Planning-Annual-Report-PDF'))
# (name, what, status, date, place key, kind)
DEV = [
 ('Exton Square Mall redevelopment (ARD Exton Square)', 'Master plan for a mixed-use town center on the 75-acre mall site: 718 homes, offices, shops and restaurants; Boscov’s stays.', 'Denied by supervisors Oct. 22, 2025; a county judge overturned the denial in Nov. 2026', '2026-11', 'Exton Square Mall', 'Mixed use'),
 ('Regency at Valley Creek (Valley Creek Homes)', 'Active-adult community of up to 317 homes on 100 acres along Swedesford Rd, with renovation of the historic Pickwick mansion.', 'Approved Mar. 26, 2025', '2025-03', '301 Church Farm Ln', 'Residential'),
 ('Exton Park, Phase II', 'Parking, trail, restrooms, outdoor stage, playground and courts at the township’s Exton Park.', 'Approved May 28, 2025', '2025-05', 'Exton Park', 'Parks'),
 ('Exton Elementary School addition', '4,380 sq ft addition replacing temporary modular classrooms.', 'Approved July 9, 2025', '2025-07', '301 Hendricks Ave', 'School'),
 ('Fred Beans (Exton Pro Realty)', '9,600 sq ft addition and a new 22,000 sq ft vehicle service building at 206 S. Whitford Rd.', 'Approved Feb. 12, 2025', '2025-02', '206 S Whitford Rd', 'Commercial'),
 ('Hoadley Tract (Meadow Developers)', '8 single-family lots on Grove Rd served by an extension of Memory La.', 'Approved Dec. 10, 2025', '2025-12', '1270 Grove Rd', 'Residential'),
 ('Kirkland Ave subdivision', '4.4-acre lot split into 3 lots.', 'Approved Sept. 10, 2025', '2025-09', '1375 Kirkland Ave', 'Residential'),
 ('Weston property (Weston Partners II)', '49 cluster single-family homes on the 53-acre Weston Solutions campus, with reuse of the historic Morstein Mansion.', 'Under review (conditional use)', '2025', '1400 Weston Way', 'Residential'),
 ('Exton Market Realty', '18,383 sq ft retail building and a drive-thru restaurant at 222 N. Pottstown Pike.', 'Under review', '2025', None, 'Commercial'),
 ('Collegium Charter School athletic fields', 'Fields and parking at 501–559 Clover Mill Rd (revised plan).', 'Under review', '2025', '501 Clover Mill Rd', 'School'),
 ('Whitford Mill Properties', '9,398 sq ft warehouse/storage building at 411 Clover Mill Rd.', 'Under review', '2025', '411 Clover Mill Rd', 'Industrial'),
 ('Shenkin property', '4-acre lot at 1358 Glen Echo Rd into 5 lots.', 'Under review', '2025', '1358 Glen Echo Rd', 'Residential'),
 ('Green Fig Land — stormwater for a data center', 'Stormwater basins at 215 Valley Creek Blvd serving a data center project whose buildings are in East Whiteland.', 'Under review', '2025', None, 'Industrial'),
 ('Pierce Middle School', 'Land development plan (revised plan) on the Planning Commission’s Dec. 1, 2026 agenda.', 'On the Dec. 1, 2026 Planning Commission agenda', '2026-12', 'Pierce Middle School', 'School'),
 ('Town Center zoning amendment', 'Limits Town Center residential density to 6 units per acre, apartments only, not on ground floors.', 'Adopted Feb. 12, 2025', '2025-02', None, 'Zoning'),
]

STATS = {'pop2020': 19632, 'area': 12.92, 'founded_split': 1765, 'whiteland_formed': 1704}
