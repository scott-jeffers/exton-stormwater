# "Learn" section: how stormwater works in West Whiteland. Plain, professional language.
# Each topic: (id, title, short label, lead, body paragraphs, key facts, figure, source keys from storm.SRC or extra links)

DIAGRAMS = {
'watershed': '''<svg viewBox="0 0 760 300" role="img" aria-labelledby="dgw" class="dgm"><title id="dgw">Path of rain from West Whiteland to the Delaware River</title>
<defs><marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#1f6b73"/></marker></defs>
<rect x="0" y="0" width="760" height="300" rx="14" fill="#e3efee"/>
<g font-family="Public Sans,system-ui,sans-serif" font-size="14" fill="#18252b">
<g transform="translate(40 60)"><rect width="150" height="96" rx="10" fill="#fff" stroke="#c8d6d4"/><text x="16" y="30" font-weight="700" font-size="15">Roofs, roads,</text><text x="16" y="50" font-weight="700" font-size="15">parking lots</text><text x="16" y="74" fill="#4a5a61" font-size="13">in West Whiteland</text></g>
<g transform="translate(225 60)"><rect width="150" height="96" rx="10" fill="#fff" stroke="#c8d6d4"/><text x="16" y="30" font-weight="700" font-size="15">Inlets, pipes,</text><text x="16" y="50" font-weight="700" font-size="15">swales, basins</text><text x="16" y="74" fill="#4a5a61" font-size="13">township storm system</text></g>
<g transform="translate(410 60)"><rect width="150" height="96" rx="10" fill="#fff" stroke="#c8d6d4"/><text x="16" y="30" font-weight="700" font-size="15">Valley Creek</text><text x="16" y="50" fill="#4a5a61" font-size="13">and small tributaries</text><text x="16" y="70" fill="#4a5a61" font-size="13">through Exton</text></g>
<g transform="translate(595 60)"><rect width="135" height="96" rx="10" fill="#fff" stroke="#c8d6d4"/><text x="16" y="30" font-weight="700" font-size="15">East Branch</text><text x="16" y="50" font-weight="700" font-size="15">Brandywine</text><text x="16" y="74" fill="#4a5a61" font-size="13">at Downingtown</text></g>
<path d="M190 108h30M375 108h30M560 108h30" stroke="#1f6b73" stroke-width="3" marker-end="url(#ar)"/>
<path d="M662 156v40H120" fill="none" stroke="#1f6b73" stroke-width="3" stroke-dasharray="2 6" stroke-linecap="round"/>
<g transform="translate(40 206)"><rect width="690" height="60" rx="10" fill="#12464c"/><text x="20" y="27" fill="#fff" font-weight="700" font-size="15">Brandywine Creek → Christina River → Delaware River at Wilmington</text><text x="20" y="47" fill="#b9d2d2" font-size="13">Storm sewers are not treated: what goes down an inlet ends up in the creek.</text></g>
<text x="40" y="38" font-weight="700" fill="#12464c" font-size="16">Where a raindrop goes</text>
</g></svg>''',
'runoff': '''<svg viewBox="0 0 760 280" role="img" aria-labelledby="dgr" class="dgm"><title id="dgr">Share of rain that runs off a forest compared with a parking lot</title>
<rect width="760" height="280" rx="14" fill="#f1f2ee"/>
<g font-family="Public Sans,system-ui,sans-serif" fill="#18252b">
<text x="30" y="38" font-weight="700" font-size="16" fill="#12464c">Same storm, different surface</text>
<g transform="translate(30 60)"><text y="16" font-size="14" font-weight="700">Woods and meadow</text>
<rect y="28" width="330" height="26" rx="5" fill="#d6dbd7"/><rect y="28" width="33" height="26" rx="5" fill="#145ab4"/><text x="342" y="47" font-size="13">~10% runs off</text>
<text y="84" font-size="13" fill="#4a5a61">Most soaks in or is taken up by plants.</text></g>
<g transform="translate(30 165)"><text y="16" font-size="14" font-weight="700">Roofs and pavement</text>
<rect y="28" width="330" height="26" rx="5" fill="#d6dbd7"/><rect y="28" width="181" height="26" rx="5" fill="#145ab4"/><text x="342" y="47" font-size="13">~55% runs off</text>
<text y="84" font-size="13" fill="#4a5a61">Water reaches the creek faster, hotter and dirtier.</text></g>
<g transform="translate(520 60)"><rect width="210" height="190" rx="12" fill="#fff" stroke="#d6dbd7"/><text x="18" y="34" font-size="13" fill="#4a5a61">1 inch of rain on</text><text x="18" y="56" font-size="15" font-weight="700">a 2,000 sq ft roof</text><text x="18" y="104" font-size="38" font-weight="800" fill="#12464c" font-family="Bricolage Grotesque,system-ui">1,250</text><text x="18" y="128" font-size="14" font-weight="700">gallons</text><text x="18" y="160" font-size="12" fill="#4a5a61">about 25 bathtubs, all</text><text x="18" y="176" font-size="12" fill="#4a5a61">leaving the gutters at once</text></g>
</g></svg>''',
'basin': '''<svg viewBox="0 0 760 260" role="img" aria-labelledby="dgb" class="dgm"><title id="dgb">Cross-section of a stormwater detention basin</title>
<rect width="760" height="260" rx="14" fill="#f1f2ee"/>
<g font-family="Public Sans,system-ui,sans-serif" font-size="13" fill="#18252b">
<text x="30" y="36" font-weight="700" font-size="16" fill="#12464c">How a detention basin works</text>
<path d="M30 200 L150 200 L230 120 L560 120 L640 200 L730 200 L730 240 L30 240z" fill="#c9b99a"/>
<path d="M150 200 L230 120 L560 120 L640 200z" fill="#e3efee"/>
<path d="M186 164 L604 164 L640 200 L150 200z" fill="#6db3b8"/>
<path d="M150 200 L640 200" stroke="#5e8a3a" stroke-width="4"/>
<rect x="560" y="132" width="14" height="70" fill="#4a5a61"/><rect x="574" y="188" width="70" height="10" fill="#4a5a61"/>
<path d="M40 150 C 90 150, 120 170, 170 182" fill="none" stroke="#145ab4" stroke-width="3" marker-end="url(#ar2)"/>
<defs><marker id="ar2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#145ab4"/></marker></defs>
<text x="36" y="140">Runoff in</text>
<text x="300" y="155" font-weight="700">Stores the peak of the storm</text>
<text x="596" y="120">Outlet structure</text><text x="596" y="136" fill="#4a5a61">lets water out slowly</text>
<text x="210" y="225" fill="#18252b">Grass bottom and slopes: mow, keep woody growth off the berm</text>
<text x="36" y="78" fill="#4a5a61">Most basins are dry between storms. They fail when the outlet clogs, the berm erodes, or trees grow on it.</text>
</g></svg>''',
'karst': '''<svg viewBox="0 0 760 260" role="img" aria-labelledby="dgk" class="dgm"><title id="dgk">How concentrated water opens a sinkhole in limestone</title>
<rect width="760" height="260" rx="14" fill="#f1f2ee"/>
<g font-family="Public Sans,system-ui,sans-serif" font-size="13" fill="#18252b">
<text x="30" y="36" font-weight="700" font-size="16" fill="#12464c">Why concentrated water causes sinkholes</text>
<rect x="30" y="90" width="700" height="60" fill="#b9a27a"/><text x="44" y="125" font-weight="700">Soil</text>
<rect x="30" y="150" width="700" height="86" fill="#cfcabd"/><text x="44" y="200" font-weight="700">Limestone bedrock</text>
<path d="M300 150 q20 40 0 86 M420 150 q-15 45 5 86 M540 150 q15 40 -5 86" stroke="#9a9384" stroke-width="2" fill="none"/>
<path d="M392 150 q-30 -12 -24 -44 q20 -20 44 0 q8 30 -20 44z" fill="#f1f2ee" stroke="#8a7a5a"/>
<path d="M395 150 q6 30 -4 60 q-4 16 6 26" stroke="#145ab4" stroke-width="3" fill="none"/>
<rect x="378" y="52" width="10" height="38" fill="#4a5a61"/><path d="M383 90 v8" stroke="#145ab4" stroke-width="5"/>
<text x="400" y="66" font-weight="700">One downspout or leak, same spot, every storm</text>
<text x="400" y="84" fill="#4a5a61">washes soil down cracks in the rock until the surface drops</text>
<text x="44" y="70" fill="#4a5a61">Spread water out,</text><text x="44" y="84" fill="#4a5a61">don't pipe it to one hole</text>
</g></svg>''',
'odds': '''<svg viewBox="0 0 760 240" role="img" aria-labelledby="dgo" class="dgm"><title id="dgo">Chance of at least one storm of each size over 30 years</title>
<rect width="760" height="240" rx="14" fill="#f1f2ee"/>
<g font-family="Public Sans,system-ui,sans-serif" font-size="13" fill="#18252b">
<text x="30" y="36" font-weight="700" font-size="16" fill="#12464c">Chance of at least one, over a 30-year mortgage</text>
<g transform="translate(30 60)">
<text y="18" font-weight="700">10-year storm</text><rect x="150" y="4" width="460" height="20" rx="4" fill="#d6dbd7"/><rect x="150" y="4" width="440" height="20" rx="4" fill="#12464c"/><text x="620" y="19" font-weight="700">96%</text>
<text y="58" font-weight="700">25-year storm</text><rect x="150" y="44" width="460" height="20" rx="4" fill="#d6dbd7"/><rect x="150" y="44" width="327" height="20" rx="4" fill="#1f6b73"/><text x="620" y="59" font-weight="700">71%</text>
<text y="98" font-weight="700">100-year storm</text><rect x="150" y="84" width="460" height="20" rx="4" fill="#d6dbd7"/><rect x="150" y="84" width="120" height="20" rx="4" fill="#e3a72f"/><text x="620" y="99" font-weight="700">26%</text>
<text y="140" fill="#4a5a61">A "100-year storm" has a 1% chance in any year. It can happen two years in a row.</text>
</g></g></svg>''',
}

TOPICS = [
 ('watershed', 'Where our water goes', 'Watershed',
  'Most of West Whiteland drains to Valley Creek, which joins the East Branch of the Brandywine near Downingtown. Areas along the southern and eastern edges drain to other headwater streams, including Broad Run and the upper reaches of Chester and Ridley creeks.',
  ['Valley Creek flows southwest across the township through Exton, collecting water from dozens of small tributaries and thousands of feet of storm pipe on the way.',
   'Storm sewers and sanitary sewers are separate systems. Rain that enters a street inlet is not treated; it flows straight to the nearest creek, along with anything it picks up — sediment, lawn chemicals, oil, pet waste and litter.'],
  [('Valley Creek → East Branch Brandywine', 'at Downingtown'), ('Storm inlets', 'flow untreated to the creek')],
  ('diagram', 'watershed'), []),
 ('runoff', 'Why there is more runoff than there used to be', 'Runoff',
  'Roofs, driveways and parking lots stop rain from soaking in. The more hard surface a watershed has, the more water reaches the creek, and the faster it gets there.',
  ['Much of West Whiteland was built in the 1970s through the 1990s, before current stormwater rules. Township staff have noted that a large share of today’s runoff comes from these older neighborhoods and from basins that have fallen into disrepair, rather than from new development.',
   'Faster, larger flows scour stream banks. The eroded soil — sediment — is the main pollutant the state permit requires the township to reduce.'],
  [('1 inch on 1 acre', '27,154 gallons'), ('Runoff, woods vs. pavement', 'about 10% vs. 55% (EPA)')],
  ('diagram', 'runoff'), ['cp_jan26']),
 ('basins', 'Stormwater basins', 'Basins',
  'There are more than 200 stormwater basins in the township. They hold back the peak of a storm and release it slowly, which protects neighborhoods downstream.',
  ['Most basins are “dry” detention basins: grassy bowls with an outlet structure that drains them within a day or two. Some hold a permanent pool, and newer ones are designed to soak water into the ground.',
   'Many basins belong to homeowners associations, not the township. A basin only works if its outlet stays clear, its berm stays intact and trees are kept off the embankment. Some HOAs have declined redesigns for cost or appearance, which is one reason the township’s pollutant plan shifted to projects on township land.',
   'The regional Brandywine Flood Study found that basins help mostly at the local scale; they are not a solution to major river flooding downstream.'],
  [('Basins in the township', '200+'), ('Typical owner', 'HOA or business')],
  ('diagram', 'basin'), ['cp_jan26', 'cp_jun26_notice', 'bfs']),
 ('ms4', 'The state stormwater permit (MS4)', 'MS4 permit',
  'West Whiteland operates a “municipal separate storm sewer system,” or MS4, under a permit from the Pennsylvania Department of Environmental Protection. The permit sets what the township must do to keep pollution out of its storm drains and streams.',
  ['The permit has six standing requirements: public education, public involvement, finding and stopping illegal discharges, controlling construction runoff, managing runoff after construction, and good housekeeping at township facilities.',
   'Because local streams are impaired by sediment, the permit also requires a Pollutant Reduction Plan (PRP): a 10% cut in sediment by June 30, 2027. Credit already earned from the Keva Flats stream restoration covers part of it; the Miller Park stream restoration is planned to cover the rest.'],
  [('Sediment reduction required', '10%'), ('Deadline', 'June 30, 2027')],
  ('photo', 'inlet'), ['prp2022', 'cp_jan26', 'cp_mar26_prp']),
 ('streams', 'Stream restoration and buffers', 'Streams',
  'A healthy stream can spread out onto its floodplain in a storm. Many local streams have been cut down into deep, eroding channels, so storm flows stay concentrated and tear at the banks.',
  ['Floodplain restoration lowers the land next to the channel so high water spreads out and slows down. This is the approach planned for Miller Park, where a feasibility study found it would earn the most sediment credit.',
   'Riparian buffers — strips of trees and native plants along a stream — hold the banks together, filter runoff and shade the water. Valley Creek supports trout, which need cool, clean water. An Exton Park buffer is in the township’s capital plan.'],
  [('Miller Park estimate', '~$3.6M'), ('Exton Park buffer', '$600K in capital plan')],
  ('photo', 'streamrest'), ['cp_mar26_miller', 'budget26']),
 ('karst', 'Limestone and sinkholes', 'Karst',
  'The Chester Valley, including much of West Whiteland, sits on limestone and dolomite. Water slowly dissolves this rock, leaving cracks and voids under the soil. Geologists call this karst.',
  ['Sinkholes form when concentrated water — from a downspout, a leaking pipe, a basin or a new infiltration bed — washes soil down into those voids. The Task Force has discussed sinkholes along the Chester Valley Trail.',
   'For homeowners, the rule is simple: spread water out over a wide area and keep it away from foundations. For development, Chapter 270 of the township code addresses carbonate geology and when infiltration is or isn’t appropriate.'],
  [('Common bedrock', 'limestone, dolomite'), ('Main trigger', 'concentrated water')],
  ('diagram', 'karst'), ['ord475', 'cp_apr26_ep']),
 ('floodplains', 'Floodplains, flood maps and insurance', 'Insurance',
  'FEMA’s Flood Insurance Rate Maps show the areas with a 1% annual chance of flooding from streams. They are the official maps for flood insurance and building rules. They do not show every place that floods — street and yard flooding from heavy rain often happens outside them.',
  ['Standard homeowners policies do not cover flood damage. Flood insurance through the National Flood Insurance Program is available to any property in a participating community, inside or outside the mapped floodplain, and usually takes 30 days to take effect.',
   'The model on this site shows rain-driven flooding everywhere in the watershed, which is why it lights up places FEMA’s maps don’t. Use both: FEMA for insurance and permits, the model to understand where water collects.'],
  [('Homeowners insurance', 'does not cover floods'), ('NFIP waiting period', 'usually 30 days')],
  ('photo', 'floodroad'), []),
 ('storms', 'What a “100-year storm” means', 'Storm sizes',
  'Storm sizes describe odds, not schedules. A 100-year storm has a 1% chance of happening in any given year; a 10-year storm, 10%. Rainfall amounts for each size come from NOAA Atlas 14.',
  ['For West Whiteland, a 24-hour storm brings about 3.25 inches at the 2-year size, 4.76 inches at 10-year and 7.47 inches at 100-year. Short summer downpours can do as much damage: Ida in September 2021 dropped roughly 5½–6½ inches over the Brandywine headwaters in about six hours.',
   'Over a 30-year mortgage, the chance of at least one 100-year storm is about 26%.'],
  [('10-year, 24-hr', '4.76 in'), ('100-year, 24-hr', '7.47 in')],
  ('diagram', 'odds'), []),
]

WHO = [
 ('Clogged inlet, drainage problem or flooding on a township road', 'West Whiteland Public Works', '484-875-6020', 'tel:4848756020'),
 ('Drainage problem on a state road (Route 30, Route 100, Ship Road, Pottstown Pike and others)', 'PennDOT', '1-800-FIX-ROAD (349-7623)', 'tel:18003497623'),
 ('Mud or sediment leaving a construction site', 'Chester County Conservation District', '610-925-4920', 'tel:6109254920'),
 ('Something being dumped into a stream or storm drain; fish kill', 'PA DEP Southeast Regional Office (24 hours)', '484-250-5900', 'tel:4842505900'),
 ('A basin in your neighborhood not draining or eroding', 'Your HOA first, then Public Works', '484-875-6020', 'tel:4848756020'),
 ('Anyone in danger, water rising in a building, road washed out', 'Emergency', '911', 'tel:911'),
]
WHO_SRC = [('Green Valleys Watershed Association: report environmental issues', 'https://greenvalleys.org/report-environmental-issues/'),
           ('PA DEP Southeast Regional Office', 'https://www.pa.gov/agencies/dep/about-dep/regional-office-locations/southeast-regional-office.html'),
           ('PennDOT: report a roadway concern', 'https://www.pa.gov/en/services/penndot/report-a-roadway-concern.html')]

GLOSSARY = [
 ('Atlas 14', 'NOAA’s official rainfall statistics for the United States: how much rain falls in a storm of a given size and length.'),
 ('BMP', 'Best management practice. Any measure that reduces runoff or pollution, from a rain garden to a large basin.'),
 ('Culvert', 'A pipe or box that carries a stream or ditch under a road or driveway.'),
 ('Detention basin', 'A basin that holds stormwater temporarily and releases it slowly; usually dry between storms.'),
 ('Floodplain', 'Low land next to a stream that floods when the stream overflows its banks.'),
 ('Impervious surface', 'A surface water cannot soak through: roofs, roads, driveways, patios, parking lots.'),
 ('Infiltration', 'Water soaking into the ground. Encouraged in many places; limited in karst areas.'),
 ('Karst', 'Landscape formed on soluble rock such as limestone, with cracks, caves and sinkholes.'),
 ('MS4', 'Municipal separate storm sewer system: the township’s inlets, pipes and outfalls, and the state permit that regulates them.'),
 ('NFIP', 'National Flood Insurance Program, run by FEMA.'),
 ('Outfall', 'The point where a storm pipe empties into a stream.'),
 ('PRP', 'Pollutant Reduction Plan: the part of the MS4 permit that requires a 10% sediment cut.'),
 ('Riparian buffer', 'A strip of trees, shrubs and native plants along a stream.'),
 ('Sediment', 'Soil washed into streams; the main pollutant West Whiteland must reduce.'),
 ('Swale', 'A shallow, grassed channel that carries runoff and lets some of it soak in.'),
]
