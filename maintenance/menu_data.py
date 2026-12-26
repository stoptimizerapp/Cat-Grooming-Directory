"""Canadian operator menus. Prices are CAD. Preserve the December 10 review classes."""
from dataclasses import dataclass, asdict
from typing import Optional

CHECKED = '2026-12-26'
TAX_UNKNOWN = 'Tax treatment unlisted'
SERVICES = dict(nails='Nail trim only', bath='Bath & brush', full='Full groom / styled cut',
                lion='Lion cut', brush='Brush-out / deshedding', wash='Bath / dry, brushing unconfirmed',
                tidy='Sanitary or tidy trim', shave='Shave, style unspecified')
SETTINGS = dict(salon='Salon', home='In your home', van='Mobile van')
MENUS = {}

@dataclass(frozen=True)
class Offer:
    service: str
    title: str
    amount: Optional[float]
    kind: str = 'listed'
    upper: Optional[int] = None
    setting: str = ''

def menu(key, source, setting, detail, offers, *, book='', label='', policy='', taxes=TAX_UNKNOWN,
         extras='', cats=False, handling='', more=(), **changes):
    for o in offers:
        assert o.service in SERVICES and (o.setting or setting) in [*SETTINGS,'']
        assert o.kind in ('listed','from','range','hour','estimate','unknown')
        assert (o.amount is None) == (o.kind=='unknown')
        assert (o.kind=='range') == bool(o.upper)
        assert not o.upper or o.upper>o.amount
    assert bool(book)==bool(label)
    MENUS[str(key)] = dict(source=source, date=CHECKED, setting=setting, note=detail, policy=policy,
        tax=taxes, extras=extras, catOnly=cats, handling=handling, book=book, label=label,
        offers=[dict(asdict(o),setting=o.setting or setting) for o in offers], more=list(more), changes=changes)

def unknown(service,title,setting=''):
    return Offer(service,title,None,'unknown',setting=setting)

def price(o):
    if o['kind']=='unknown':return 'Quote needed'
    return '$'+(format(o['amount'],'.2f') if isinstance(o['amount'],float) else str(o['amount']))+dict(listed='',estimate=' estimate',hour='/hour',
        range='–$'+str(o['upper']),**{'from':'+'})[o['kind']]

O=Offer
menu(1,'https://www.prettykittycatgrooming.com/services-and-pricing','salon',
     'Pretty Kitty asks for current routine and rabies vaccination records by email or text. Its standalone lion cut skips the bath, while the package includes the complete base groom.',[
     O('nails','Nail trim',15), O('brush','Brush-out',15),
     O('bath','Short coat · bath, dry, brushing, nails, eyes and ears',65),
     O('bath','Long coat · same base care',75), O('lion','Body clip only · no bath',50),
     O('lion','Lion cut with base groom',85),O('lion','Base groom plus mane and leg shaping',95),
     O('full','Tiger / comb cut with base groom · mostly mat-free coats',100)],
     book='https://www.prettykittycatgrooming.com/contact-us',label='Send a booking enquiry',cats=True,
     handling='One cat at a time in a calm, cat-only salon.',
     extras='Mat removal adds $15, $25 or $50 by severity. Difficult handling can add $25 to a package or $10 to a small service.',
     more=['https://www.prettykittycatgrooming.com/'])
menu(2,'https://www.cattycaninesinc.com/cat-grooming','salon',
     'Use the dedicated cat bay at 7336 82 Avenue. Catty Canines requires appointments at intervals of 16 weeks or less and assesses clipper work on arrival. Its posted rates are dated July 2024.',[
     O('nails','Nail trim by appointment',20),O('bath','Short coat · bath, dry, comb, deshedding, nails, eyes and ears',110,'from'),
     O('bath','Long coat · same bath and deshed package',120,'from'),
     O('lion','Lion cut · bath, dry, nails, eyes and ears',120,'from'),
     O('full','Longer comb cut with bath, dry and comb-out',130,'from')],
     book='https://booking.moego.pet/ol/CattyCaninesInc/book',label='Check booking options',
     extras='Matting and handling fees are listed separately. Confirm the schedule and rate before committing.',
     more=['https://www.cattycaninesinc.com/'])
menu(5,'https://www.thepampurredkitty.com/','salon',
     'The Pampurred Kitty works from the groomer’s home. Bring each cat in a separate secure carrier. The basic bath varies by coat length, while a teddy trim leaves more coat than the lion cut.',[
     O('nails','Nail trim',15), O('bath','Short coat · bath, dry, comb, nails and ears',80,'from'),
     O('bath','Medium coat · same basic package',90,'from'), O('bath','Long coat · same basic package',100,'from'),
     O('lion','Wild Kitty · close body shave, bath, dry, brush, nails and ears',115,'from'),
     O('full','Floofy Kitty · teddy trim, bath, dry, deshed, nails and ears',125,'from')],
     phone='',cats=True,handling='Describes a calm cat-only room and working at the cat’s pace.',
     policy='Less than 24 hours’ notice can cost 50% of the service. A missed visit costs the full amount.',
     extras='Large breeds add $20 to packages. Mat removal starts at $30 with a full groom only.',
     book='https://thepampurredkittygroomingsalon.myonlineappointment.com/Booking/?sid=0&guid=0a041068-d217-40d5-b587-16ad920577ee&customerId=1459592',label='Open appointment request',
     hours='Tuesday–Thursday 10 am–2:30 pm, Friday 10 am–1:30 pm and Saturday 10 am–6 pm. Confirm the appointment time.')
menu(6,'https://poshpawpetspa.com/services/','salon',
     'The Posh Paw charges by time for cat baths and haircuts. Ask for the expected duration at consultation and how coat condition could change the quote.',[
     O('nails','Nail trim',18), O('bath','Luxury bath · dry, brush, nails and ears',80,'hour'),
     O('full','Luxury groom · bath package plus agreed haircut',80,'hour')],
     book='tel:+17804695875',label='Call 780-469-5875',extras='The salon assesses coat and behaviour before finalizing charges.',
     more=['https://poshpawpetspa.com/contact-us/'])
menu(7,'https://cuddlesandbubblesgrooming.com/','salon',
     'Cuddles and Bubbles limits feline work to cooperative cats. Ask about mat removal in advance. Use the grooming entrance on 10 Avenue NW, avoiding the neighbouring 10A Avenue.',[
     unknown('wash','Cat bath'),unknown('lion','Lion cut')],book='tel:+17806449657',label='Call 780-644-9657')
menu(23,'https://www.littlepawsinn.ca/copy-of-feline-1','salon',
     'Little Paws Inn prices brushing by time. For a bath, specify coat length and ask whether brushing is extra. The boarding deposit shown on the same page applies to boarding.',[
     O('brush','10 minutes of brushing',15),O('brush','30 minutes of brushing',35),O('brush','60 minutes of brushing',60),
     O('wash','Short coat · bath and nails',50,'range',60),O('wash','Long coat · bath and nails',60,'from'),
     O('lion','Lion cut · ask whether a bath is included',80)],
     book='tel:+17807572971',label='Call 780-757-2971',extras='Temperament may affect the final cost.',more=['https://www.littlepawsinn.ca/'],services=['Bath including nails','Lion cut','Timed brush-out'])
menu(31,'https://sofetch.myonlineappointment.com/Services','salon',
     'So Fetch separates feline nail visits from dog appointments. A bath or styled groom may use a waterless option depending on how the cat responds.',[
     O('nails','Feline nail trim',20,'from'),O('bath','Feline bath and brush · ears and nails',100,'from'),
     O('full','Styled groom · bath, nails and ears',120,'from')],book='https://sofetch.myonlineappointment.com/Booking',label='Request a So Fetch visit',extras='Nail caps cost $25 and require a nail service.')
menu(152,'https://pawstars.ca/cats','salon',
     'Paw Stars separates bath-and-dry visits from shaving. The $60 spot shave is for a smaller area. Confirm the area and whether you want a bath when you request a time at 3–915 McLeod Avenue.',[
     O('wash','Short coat · bath and dry',80),O('wash','Long coat · bath and dry',90),
     O('tidy','Sanitary shave',15),O('shave','Shave only',100),O('shave','Shave and bath',120),O('tidy','Spot shave',60)],
     book='https://www.petgroomerfinder.com/salon/38261/appointment',label='Request a Paw Stars visit',
     policy='Bring proof of current vaccinations. Give 24 hours’ notice to reschedule. Fees apply for late cancellations.',
     more=['https://pawstars.ca/policies','https://pawstars.ca/'],hours='By appointment. Hours vary with bookings.',
     services=['Short- or long-coat bath and dry','Shave with or without a bath','Spot shave','Sanitary shave'],
     website='https://pawstars.ca/',address='3-915 McLeod Ave, Winnipeg, MB R2G 0Y4',street='3-915 McLeod Ave')
menu(440,'https://www.combandcollargrooming.ca/','salon',
     'Comb & Collar has closed intake for new cat clients. Returning cat clients should phone the Henderson Highway salon in Winnipeg. Its dog booking links do not establish a feline appointment.',[],
     book='tel:+12044161419',label='Existing clients · call 204-416-1419',intake_notice='Existing cat clients only. Call the Henderson Highway location to arrange a visit.')
menu(441,'https://prideandgroom.ca/grooming','salon',
     'At Pride & Groom in River Heights, a lion trim and a lion trim with bathing are separate choices. Confirm how the listed base price relates to the time reserved before choosing a service.',[
     O('brush','Deshedding',65),O('lion','Shave / lion trim',95),O('bath','Brush and bath',100),O('lion','Lion trim and bath',130)],
     policy='Time booked can be charged even if the groom stops early.',extras='The salon lists $45–$95 per booked hour and potential matting or handling fees. Ask for a total.',
     book='tel:+12042218569',label='Call 204-221-8569',more=['https://prideandgroom.ca/'])
menu(234,'https://www.jujugrooms.com/cat-grooming-toronto','salon',
     'Juju Grooms in Parkdale includes nail care, deshedding and sanitary and paw-pad trims in its bath package. The teddy trim keeps more coat than the lion trim. Bring your cat in a crate and allow roughly three to four hours.',[
     O('nails','Standalone nail trim',30),O('bath','Short coat · bath, dry, deshedding, nails, sanitary and paw-pad trims',140,'from'),
     O('bath','Long coat · same bath and brush package',170,'from'),O('bath','Extra-large cat · same bath and brush package',190,'from'),
     O('lion','Lion trim · bath, dry, nails and paw pads',200,'from'),O('full','Teddy bear trim · bath, dry, nails and paw pads',220,'from')],
     taxes='HST extra',extras='Extra dematting or deshedding is $120/hour. Handling and pelt removal each start at $30 if needed.',
     handling='Describes low-impact handling and limits clips according to tolerance.',
     book='https://booking.moego.pet/ol/landing?name=JujuGrooms',label='Open Juju booking',
     policy='The salon may decline a lion trim after assessing the cat.',
     more=['https://www.jujugrooms.com/cat-faq'],website='https://www.jujugrooms.com/',
     hours='Grooming hours are Tuesday–Saturday, 9 am–6 pm. Check holiday closures before travelling.',
     services=['Nail trim','Bath and brush','Lion trim','Teddy bear haircut','Sanitary shave'])
menu(168,'https://puffnpurr.myonlineappointment.com/','salon',
     'Puff N Purr’s only cat service is a nail trim. Text for a time instead of selecting a dog grooming package. New clients should check the questionnaire instructions first.',[
     unknown('nails','Cat nail trim by appointment')],book='sms:+19055080123',label='Text 905-508-0123',phone='+1 905-508-0123',sms='+19055080123')
menu(486,'https://www.k9flossboss.com/services','salon',
     'K9 FlossBoss handles grooming exclusively at 418 Consumers Road in North York. The quick trim pairs nails with sanitary care. Its updated menu also lists baths and haircuts, so check the requested option with the grooming team. Mobile dental dates do not apply.',[
     O('nails','Nail trim',25,'from'),O('tidy','Quick trim · nails and sanitary care',40,'from'),
     O('brush','15 minutes of brushing and nails',50,'from'),O('bath','Bath, blow-dry, brush, nails and ears',100,'from'),
     O('full','Haircut without bath · nails, ears, sanitary trim, paw pads and brush',120,'from'),
     O('full','Haircut with bath and dry · nails, ears, sanitary trim, paw pads and brush',150,'from')],
     book='https://www.k9flossboss.com/book-appointment',label='Check North York appointments',
     phone='+1 942-881-2677',policy='Contact grooming at 942-881-2677. The cancellation window is 48 hours.',
     extras='Weight, coat and time between grooms can affect rates.',handling='The provider describes gentle handling and adjustments for anxiety.',
     services=['Nail trim','Quick trim','Brush-out','Bath and brush','Full haircut with or without a bath'])
menu(496,'https://www.toptiertails.com/book-online','salon',
     'Top Tier Tails in Etobicoke distinguishes a towel bath from a full bath and blow-dry on its lion-cut menu. Check which finish is included. Call ahead for nail trims even when a walk-in may be possible.',[
     O('nails','Cat nail trim with clippers',20,'from'),O('bath','Bath, dry, brush, nails and ears',95,'range',145),
     O('tidy','Tidy and sanitary trim · no bath',65,'range',100),O('lion','Lion cut · waterless towel bath, nails and ears',100,'range',145),
     O('lion','Lion cut · bath, dry, nails and ears',130,'range',180)],
     book='https://www.toptiertails.com/book-online',label='Request a Top Tier visit',
     more=['https://www.toptiertails.com/','https://www.toptiertails.com/get-a-quote'],
     handling='One-to-one appointments with pauses or a change of plan if stress rises.',
     hours='Office hours are Monday–Saturday, 9 am–5 pm. Confirm the cat groomer’s appointment time separately.',
     services=['Cat nail trim','Bath and brush','Dry tidy','Sanitary trim','Lion cut with towel bath or full bath'])
menu(177,'https://nadiasgrooming.ca/','salon',
     'Nadia’s Grooming has moved to Unit 15, 108 Corporate Drive in Scarborough. Text for an appointment. The salon lists tax-inclusive starting prices for a bath and brush by coat length and a separate lion cut.',[
     O('bath','Short coat · bath, brushing, nails, sanitary trim and ears',50,'from'),
     O('bath','Long coat · same bath and brush package',60,'from'),
     O('lion','Lion cut · nails and ears',70,'from')],
     taxes='HST included',extras='Coat condition, size and behaviour affect the quote.',
     handling='Quiet, cage-free, one-to-one care with gentle handling.',
     book='sms:+14167973545',label='Text 416-797-3545',sms='+14167973545',phone='+1 416-797-3545',
     address='108 Corporate Drive, Unit 15, Scarborough, ON M1H 3H9',street='108 Corporate Drive, Unit 15',
     postal_code='M1H 3H9',website='https://nadiasgrooming.ca/',moved=True)
menu(410,'https://www.pawenvyto.com/cat-services','salon',
     'Paw Envy uses two groomers for cat visits on Annette Street. Its lion cut includes bathing. If the dryer is a concern, ask about the different drying options before requesting a visit.',[
     O('nails','Nail trim',20),O('wash','Cat bath · ask about brushing',80,'range',100),O('lion','Lion cut with bath',125)],
     handling='Two groomers work together to reduce stress. Ear covers and a brush dryer are among the options.',
     book='https://booking.moego.pet/ol/book?name=PawEnvyPetGrooming',label='Open Paw Envy booking')
menu(155,'https://muddypaws.ca/cats','salon',
     'Muddy Paws in Guildwood usually schedules express cat appointments on Wednesdays. Ask if you need to stay. The base rate assumes visits every six to eight weeks, and a lion clip builds on that package.',[
     O('nails','Standalone nail trim',25),O('wash','Regular clients · bath, dry, nails and ears',145),
     unknown('lion','Base package plus lion clip · confirm total')],
     book='tel:+14167241637',label='Call 416-724-1637',policy='Give 48 hours’ notice for cancellations.',
     taxes='HST extra',extras='The menu adds $20 or $25 for matted coats depending on condition.',
     more=['https://muddypaws.ca/grooming-appointment'],services=['Nail trim','Bath and dry','Lion clip','Sanitary trim'])
menu(474,'https://www.mi-hotel.ca/en/grooming/','salon',
     'MiHotel in Scarborough books one cat at a time in a private room. Grooming can be arranged without a boarding stay. The groomer confirms the estimate after meeting your cat.',[
     O('bath','Short coat · bath, dry, brush and hygiene trim',80,'estimate'),
     O('bath','Long coat · same bath and tidy',90,'estimate'),O('bath','Large frame · same bath and tidy',100,'estimate'),
     O('full','Comb cut · short coat, long coat or large frame',140,'estimate'),
     O('lion','Short coat · lion cut',130,'estimate'),O('lion','Long coat · lion cut',140,'estimate'),
     O('lion','Large frame · lion cut',150,'estimate')],cats=True,handling='Private cat-only grooming with breaks for timid cats.',
     book='tel:+16475266431',label='Call 647-526-6431',extras='Nails are listed as a $15 extra. Ask about breed-specific rates.',
     services=['Cat-only private grooming','Bath and tidy','Comb cut','Lion cut','Nails as an extra'])
menu(476,'https://nestgroomingstudio.ca/services','salon',
     'Nest in Midtown includes paw-pad tidying, nails and ears in its cat bath. Ask for the full groom if you want a body clip, and check how much extra time the salon sets aside for breaks.',[
     O('bath','Bath and tidy · dry, brush, paw pads, ears and nails',150,'from'),
     O('full','Bath and tidy plus styling and full-body clipping',175,'from')],
     book='https://book.squareup.com/appointments/srtq0yusiy6bc3/location/LKPG6V0SKPQH6/services',label='View Nest appointments',
     taxes='Tax extra',extras='Estimates depend on size, coat, behaviour and breed.')
menu(484,'https://pethousegta.ca/cat-services/','salon',
     'Pet House on The Queensway offers a dry brush-out for either coat length. Its long-haired full groom can include a haircut. The short-haired package focuses on deshedding and hygiene. Bring a secure carrier.',[
     O('nails','Nail trim only',20),O('brush','Short coat · brushing, nails and ears',80),O('brush','Long coat · brushing, nails and ears',90),
     O('full','Short coat · bath, deshed, sanitary trim, nails and ears, no body cut listed',130),
     O('full','Long coat · bath, detangling, brush, trim or haircut, nails and ears',145)],
     handling='Individual appointments in a dedicated feline area with gentle handling.',
     book='https://booking.moego.pet/ol/PetHouseInc/book',label='Open Pet House booking',
     extras='Heavy matting or additional handling may increase the price.',
     services=['Nail trim','Brush-out','Short- or long-coat full groom'])
menu(513,'https://thecaninepalace.ca/cat-services-1','salon',
     'The Canine Palace on Parliament Street prices a clip and a clip with bathing separately. Its full services include nails, ears and a sanitary trim. The appointment form asks for preferred times and current vaccination records.',[
     O('nails','Nail trim only',25),O('wash','Short coat · bath',90,'from'),O('wash','Long coat · bath',100,'from'),
     O('lion','Lion cut without bath',140,'from'),O('lion','Lion cut and bath',165,'from'),
     O('full','Teddy trim without bath',150,'from'),O('full','Teddy trim and bath',175,'from')],
     book='https://thecaninepalace.ca/contact-us-1',label='Request a visit',
     extras='Brushing or deshedding as a standalone service is $1 per minute.')
menu(649,'https://purrdypawsspa.com/mobile-spa-feline/','van',
     'Purrdy Paws lists a separate van menu for Ottawa. Confirm your address is on the route. Choose a tail finish for a lion cut and check the coat and age restrictions with the groomer first.',[
     O('nails','One cat · mobile nail visit',45),O('bath','Short coat · bath, dry, comb, nails, eyes and ears',110,'range',125),
     O('bath','Medium coat · bath, dry, comb, nails, eyes and ears',115,'range',130),O('bath','Long coat · bath, dry, comb, nails, eyes and ears',120,'range',140),
     O('lion','Pom tail · lion clip, bath, dry, comb, nails, eyes and ears',148),O('lion','Full tail · same lion package',155),
     O('full','Teddy / comb cut · bath, dry, nails and torso trim',170)],
     book='https://purrdypawsspa.com/book-online/',label='Request a van appointment',
     extras='Minimum stop $45. Weight and matting fees may apply. Late cancellation costs $50 the day before or $100 on the day.',
     policy='A carrier is required. Ask about age and coat limits for clips. The form requests vaccination records.',
     services=['Van nail trim','Bath and comb-out','Lion cut','Teddy / comb cut'])
menu(128,'https://www.paw-fectpets.ca/cat-grooming','home',
     'Michelle’s Paw-fect Pets works inside your home in the Orangeville area. Set aside a small room and a tub for wet bathing. For a lion cut, ask whether to include a bath.',[
     unknown('bath','Bath with brushing, sanitary tidy and nails'),unknown('lion','Lion clip with nails · optional bath'),
     unknown('brush','Brush and deshed with no-rinse bath')],book='https://www.paw-fectpets.ca/booking-calendar/cat-grooming',label='Check home appointments')
menu(47,'https://www.lesismeow.com/','home',
     'Les Is Meow visits Calgary homes for feline grooming. Text your area and requested service. Clarify whether wet or dry bathing will be used and what to prepare before the groomer arrives.',[
     unknown('nails','Nail clipping'),unknown('wash','Wet or dry bath')],book='sms:+15875774902',label='Text 587-577-4902')
menu(56,'https://wigglewaggrooming.ca/','',
     'Wiggle Wag’s Leduc home salon and house-call menu have different fees. New client intake is closed. Existing clients can text to request their usual setting.',[
     O('lion','House call · lion cut',90,setting='home'),O('brush','House call · brush-out',40,setting='home'),O('nails','House call · nail trim',20,setting='home'),
     O('nails','At the groomer’s home salon · nail trim',10,setting='salon'),O('lion','Salon · lion cut only',80,setting='salon'),
     O('lion','Salon · lion cut and bath',90,setting='salon'),O('wash','Salon · bath for short or long hair',85,setting='salon'),
     O('full','Salon · bath, dry and comb clip',100,setting='salon')],
     book='sms:+14314465809',label='Existing clients · text 431-446-5809',accepting_new=False,sms='+14314465809',phone='+1 431-446-5809',
     intake_notice='New client intake is closed. Returning clients can text for a visit.')
menu(567,'https://www.zoomzoomgroom.com/prezoomably-cats/grooming-options/','salon',
     'PreZoomably Cats has a dog-free salon on Winnipeg Street in Regina. Its page gives conflicting information about mobile appointments, so only salon care is shown here. Ask which coat trims are included.',[
     unknown('bath','Bath and brush-out'),unknown('full','Full-service grooming with hygiene or comfort trims')],cats=True,
     handling='The salon describes a quiet cat-only environment and patient handling.',
     book='https://www.zoomzoomgroom.com/prezoomably-cats/request-an-appointment/',label='Request a salon appointment',
     phone='+1 306-533-9155',mobile=False,mobile_note='The provider’s mobile information conflicts. Confirm the setting directly.',groups=['bath','coat'])
menu(178,'https://mobilepetspaw.ca/pages/cat-grooming','',
     'Mobile Pet S’Paw lists Brampton and surrounding areas. Its cat menu includes a waterless bath with services, with a full bath available separately for cuts. Ask where the work takes place and confirm travel fees.',[
     O('nails','Nail trim',20),O('bath','Bath, blow-dry and brush-out',95),O('lion','Lion cut · full wet bath extra',95,'range',115),
     O('brush','Deshedding by coat and size',65,'range',85)],taxes='Tax extra',
     extras='Extended routes, matting and extra handling can change the quote.',
     book='tel:+16477087897',label='Call 647-708-7897',more=['https://mobilepetspaw.ca/pages/about-us'])
menu(174,'https://www.stephaniespetgroomingburlington.com/services-4','',
     'Stephanie’s in Burlington offers salon coat care and a smaller house-call menu. Request the home rate separately. A salon lion cut does not establish a house-call haircut.',[
     O('nails','Salon nail trim',10,setting='salon'),O('lion','Salon lion cut',70,'range',100,'salon'),
     unknown('nails','In-home nail trim · ask for travel price','home'),unknown('brush','In-home brush-out','home'),
     unknown('tidy','In-home sanitary trim','home')],book='tel:+19058025460',label='Call 905-802-5460 (cell)',
     more=['https://www.stephaniespetgroomingburlington.com/'])

menu(95,'https://www.1purr4paws.com/services','salon',
     '1purr4paws in Nanaimo includes bathing, ear cleaning and nails with full grooms. The longer teddy clip needs a coat in good condition. Phone or email Jenna for an appointment.',[
     O('nails','Four-paw nail trim',16.20,'estimate'),O('bath','Short coat · comb-out, bath, ears and nails',97.50,'estimate'),
     O('bath','Medium or long coat · comb-out, bath, ears and nails',112.50,'estimate'),
     O('lion','Lion trim with full grooming package',112.50,'estimate'),O('full','Teddy / comb clip with bath, ears and nails',122.50,'estimate')],
     cats=True,handling='The provider describes a quiet, low-stress cat-only salon.',
     taxes='GST extra',extras='All figures are approximate. Matting, loose coat or extra handling may increase the bill.',
     policy='Severe matting rules out a comb-out. Discuss handling limits before booking.',
     book='tel:+12507166219',label='Call 250-716-6219',more=['https://www.1purr4paws.com/book-an-appointment','https://www.1purr4paws.com/'],
     address='6439 Portsmouth Rd, Unit E, Nanaimo, BC V9V 1R6',postal_code='V9V 1R6',phone='+1 250-716-6219',
     hours='Thursday to Saturday, 8 am–5 pm by appointment.',booking='Call 250-716-6219 or use the email listed on the appointment page.')
menu(475,'https://royalpawsdogspa.com/cat-grooming','salon',
     'Royal Paws uses dry shampoo for its lion cut and all-over tidy. Ask about Sunday cat appointments downstairs at Global Pet Foods on Ellesmere Road. The salon screens cats before accepting them.',[
     O('nails','Nail trim',30),O('tidy','Dry shampoo and all-over tidy',100,'range',110),
     O('lion','Dry shampoo and lion cut',130,'range',145)],
     phone='+1 647-373-5955',book='tel:+16473735955',label='Call 647-373-5955',more=['https://royalpawsdogspa.com/'],
     policy='Cat services by appointment on Sundays only. Confirm eligibility first.',extras='Ear cleaning is listed at $10. Check which extras are included.',
     address='122 Ellesmere Rd, Scarborough, ON M1R 4C4',postal_code='M1R 4C4',hours='Sunday cat appointments only. Ask for a time.',
     groups=['nails','coat'],services=['Cat nail trim','Dry shampoo and tidy','Lion cut with dry shampoo','Ear cleaning'])
for key,branch,phone,url,detail in [
 (153,'North York','416-780-9480','https://booking.moego.pet/ol/book?name=FurBar',
  'At Fur Bar on Dufferin Street, ask for the short-coat package for bathing and deshedding. Paw pads and a sanitary shave are optional for short coats. Call North York before a walk-in nail visit.'),
 (372,'King West','416-366-7729','https://booking.moego.pet/ol/landing?name=FurBarToronto',
  'Fur Bar on King West includes paw-pad trimming and a sanitary shave with its long-coat package. A comb cut leaves more length than the lion trim. Check for a cat groomer before visiting for nails.')]:
    menu(key,'https://www.furbar.ca/catgrooming','salon',detail,[
       unknown('nails','Walk-in nail trim · call first'),unknown('bath','Full coat · bath, dry, brush, deshed and nails'),
       unknown('lion','Lion trim including bath, drying and nails'),unknown('full','Teddy / comb cut with bathing and drying')],
       phone='+1 '+phone,book=url,label='Check '+branch+' appointments',
       policy='A walk-in depends on a cat groomer being present. Call '+phone+' first.',
       booking='Select '+branch+' and confirm the cat groomer’s schedule at '+phone+'.',
       services=['Walk-in nail trim if staffed','Bath and brush','Comb cut','Lion trim'])

menu(3,'https://www.canddgrooming.com/','salon',
     'For a visit near West Edmonton Mall, call Cats & Dogs Grooming Services and describe how your cat settles into unfamiliar places. Ask which coat services are available at the studio.',[],
     handling='The studio allows settling-in time and describes quiet, individually paced grooming.',
     book='tel:+15875456363',label='Call 587-545-6363',website='https://www.canddgrooming.com/',
     booking_url='https://www.canddgrooming.com/',booking_label='Read provider service information')
menu(18,'https://www.premiumpetstyling.ca/our-policies','salon',
     'Premium PetStyling marks the stylists who work with cats. Select a feline stylist and send up-to-date veterinary vaccination paperwork, including rabies, by the appointment. Saturdays are excluded for cats.',[],
     policy='Cat visits require a $50 non-refundable booking deposit. Give 48 hours’ notice for changes. Ask how the deposit applies to a completed visit.',
     book='https://www.premiumpetstyling.ca/online-booking',label='Request a feline stylist',
     more=['https://www.premiumpetstyling.ca/faq'],hours='No Saturday cat appointments. Confirm the feline stylist’s hours directly.')
menu(154,'https://booboopetgroomingservices.ca/cat-grooming/','salon',
     'BooBoo on Lake Shore Boulevard West offers individual nail care and lion cuts. Tell the salon before booking if bathing may be difficult so you can discuss a different approach.',[
     unknown('nails','Cat nail trim'),unknown('wash','Shampoo and conditioning'),unknown('lion','Lion cut')],
     handling='The salon describes a quiet, separate downstairs cat room and adjustments for bath tolerance.',
     book='tel:+14162557387',label='Call 416-255-7387',more=['https://booboopetgroomingservices.ca/lion-cuts-for-cats/','https://booboopetgroomingservices.ca/cat-nail-trimming/'],
     services=['Nail trim','Shampoo and conditioning','Lion cut','Ear cleaning'])
menu(161,'https://pawfectspa.com/prices/','salon',
     'Pawfect Spa on St. Clair West prices the deluxe bath and full groom by breed. These examples use domestic shorthair and medium- or longhair rows. Ask which row and haircut apply to your cat.',[
     O('nails','Feline nail trim only',39),O('bath','Domestic shorthair · deluxe bath with up to 15 minutes of brushing',259,'from'),
     O('bath','Domestic medium or long hair · deluxe bath',273,'from'),O('full','Domestic shorthair · full groom',289,'from'),
     O('full','Domestic medium or long hair · full groom',303,'from'),unknown('lion','Lion cut · ask for style-specific price')],
     book='https://pawfectspa.com/booking/',label='Request a Pawfect Spa appointment',
     extras='Extra brushing, dematting and excessive undercoat removal cost more.',
     policy='The form describes a non-refundable deposit of 50% of the full groom plus HST and 48 hours for rescheduling. Confirm which terms apply to smaller visits. First-time clients with pets over six months need proof of rabies vaccination unless exempted by a vet.',
     more=['https://pawfectspa.com/lion-cuts-for-cats-toronto/','https://pawfectspa.com/cat-nail-trimming-toronto/'],
     services=['Cat nail trim','Deluxe bath','Full groom','Lion cut'])
menu(164,'https://houndandpurr.com/pet-services/cat-services','salon',
     'Hound & Purr on The Queensway posts a general cat grooming minimum of $150. It does not assign that figure to a specific treatment. Ask for an estimate for the brush-out, bath or trim you need.',[
     unknown('wash','Cat bath · individual rate unlisted'),unknown('brush','Brush-out · individual rate unlisted')],
     policy='The spa lists a $25 fee for cancellations with less than 48 hours’ notice. Dematting may cost extra.',
     book='tel:+14162539494',label='Call 416-253-9494',services=['Cat bath','Brush-out','Coat trim'])
menu(485,'https://www.thepetspawandlounge.com/services/','salon',
     'The Pet Spaw & Lounge in Etobicoke offers a waterless alternative when a wet bath is too much. Ask whether the full package will use a lion-style clip or a brush-out and confirm any matting charges.',[
     O('brush','Short hair · brush-out, nails, ears and sanitary shave',95,'from'),
     O('brush','Long hair · brush-out, nails, ears and sanitary shave',105,'from'),
     O('full','Full groom · bath, dry, nails, ears and clip or brush-out',155,'from'),
     unknown('lion','Lion-style option on full groom · confirm total')],
     taxes='HST extra',extras='Brush-out extras include mat removal from $20 and a bath for $15 if tolerated.',
     policy='The salon credits a $25 new-client deposit toward the visit. Check refund and cancellation terms first.',
     book='tel:+16473503294',label='Call 647-350-3294',services=['Bath and full groom','Lion-style clip','Brush-out'])
menu(491,'https://sunnysidepup.ca/pages/online-booking','salon',
     'At Sunny Side Pup, choose the A La Carte Services professional for small cat appointments. The salon lists ear cleaning and pad or sanitary shaves alongside nails. Full cat grooms are unavailable.',[
     unknown('nails','Feline nail trim'),unknown('tidy','Pad or sanitary shave')],
     book='https://sunnysidepup.ca/pages/online-booking',label='Read à la carte booking instructions',
     booking='Select A La Carte Services for limited feline care. Check the current schedule first.',
     hours='Check the à la carte calendar for cat appointments.')
menu(493,'https://www.pawsplus.ca/dog-grooming-services-wilson-village','salon',
     'The cat section at Paws Plus on Wilson Avenue lists baths, trims and mat removal. Phone for the feline quote. The size-based bath prices above the cat section are for dogs.',[
     unknown('wash','Feline bath · request a quote')],book='tel:+14163987557',label='Call 416-398-7557')
menu(568,'https://www.zenwhiskers.ca/grooming','salon',
     'Zen Whiskers on Hansen Drive includes a hygiene tidy on request with the short- and long-coat grooms. Ask about the guard-comb finish if you want to leave length. The salon restricts lion cuts to specific circumstances.',[
     O('nails','Standalone nail trim',15),O('tidy','Sanitary trim',15),
     O('bath','Short hair · bath, dry, brush, nails and ears',65),O('bath','Long hair · bath, dry, brush, nails and ears',75),
     O('full','Teddy bear cut · bath, dry, brush, nails, ears and comb trim',95),O('lion','Lion cut · limited indications',110)],
     taxes='GST extra',extras='Prices assume minimal tangles. Extra time, matting and heavy shedding may cost more.',
     policy='Confirm eligibility for a lion cut directly before scheduling.',cats=True,
     handling='The cat-only studio schedules one grooming guest at a time and describes low-stress handling.',
     book='https://app.squareup.com/appointments/book/wot20iqis9w55x/L5QTWCV0D5P1B/start',label='Check Zen Whiskers appointments',
     services=['Nail trim','Sanitary trim','Bath and brush','Teddy cut','Conditional lion cut'])

# Explicit service selections from the prior review. No inference from names,
# nail care bundled with a groom, or mobile service in another species.
TAGS={
 'nails':'8 35 45 48 69 245 109 141 179 180 202 231 268 276 291 313 341 415 435 444 459 464 509 512 573 586 652 751 764 774 863 868 907 919 927 949 954 973 885 898 900',
 'bath':'26 77 85 97 118 130 132 175 204 275 424 444 489 512 561 586 597 716 717 738 742 866 882 883',
 'full':'8 26 39 46 54 81 85 86 94 98 141 170 265 276 291 310 345 383 586 738 742 753 885 898 900 949',
 'lion':'8 15 26 45 48 71 73 77 87 90 94 104 108 113 117 118 123 130 141 144 150 157 162 175 202 207 209 223 230 255 268 272 275 277 298 319 345 376 379 386 387 405 436 444 447 456 507 508 526 537 538 552 554 586 588 597 609 610 637 700 741 801 808 835 850 852 863 866 878 883 919 927 973',
 'brush':'118 144 231 241 379 556 561 706 741 747 835 851',
 'tidy':'13 885',
 'shave':'38 310 851 898',
 'wash':'8 38 39 49 54 67 69 75 86 89 156 198 221 246 249 255 279 289 296 303 304 307 310 322 345 355 386 406 454 478 507 530 547 747 830 851 885 900 927',
}
CAT_SALONS='49 103 198 249 326 617 716'.split()
PLACES={'salon':'8 35 48 49 53 103 141 144 198 211 221 249 255 307 310 326 386 509 507 617 716 742 753 885 949'.split(),
        'home':'107 115 341 435 655 977'.split(),'van':['301']}

def apply_reviews(records):
    for k,m in MENUS.items():
        v=records[k]
        assert v['review_status'] in ('confirmed','limited')
        changes=m['changes'].copy()
        v.update(changes)
        v['sources']=list(dict.fromkeys([m['source'],*m['more'],*v['sources']]))
        v['sources']=[x for x in v['sources'] if not (x.startswith('http:') and ('https:'+x[5:] in v['sources'] or k=='152'))]
        if k=='3':v['sources']=[m['source']]
        if k in ('18','154','161','164','485','491','493','568','475','153','372','152','177','234','486','496','155','567','56','440','168','474','484','513','178'):
            v['description']=m['note']
            v['summary']=m['note'].split('. ')[0]+'.'
            v['summary']={
                '18':'Premium PetStyling needs current vaccination records and a $50 deposit. Feline appointments exclude Saturdays.',
                '56':'Wiggle Wag is closed to new clients. Returning clients can compare house calls with home-salon rates.',
                '168':'Puff N Purr accepts cats for nail trims only. Text the salon to request a time.',
                '178':'Mobile Pet S’Paw offers nail visits, deshedding and lion cuts around Brampton. Check travel costs and where grooming takes place.',
                '440':'Comb & Collar takes returning cat clients by phone. New cat intake is closed.',
                '491':'Sunny Side Pup offers nails, ear cleaning and small hygiene trims. The salon has stopped full feline grooms.',
                '161':'Pawfect Spa on St. Clair West lists a $39 cat nail trim and separates deluxe baths from full grooms by breed.'
            }.get(k,v['summary'])
        if m['book'].startswith('https://'):
            v.update(booking_url=m['book'],booking_label=m['label'])
        elif k in ('177','168','152','7','178','56'):
            v.update(booking_url=m['source'],booking_label='Read provider service information')
        if m['book'] and v['booking'].startswith('Contact the provider'):
            v['booking']=m['label']+'. Confirm the cat service and time directly.'
        if k=='23':v['groups']=['bath','coat']
        if k=='486':v['booking']='Grooming is at the North York salon only. Call 942-881-2677 or check the booking page.'
        if k=='177':v['booking']='Text 416-797-3545 to arrange a visit at the new address.'
        if k=='174':v['booking']='Call 905-637-4143 for the salon or call or text 905-802-5460 to discuss a house call.'
        if k=='5':v['booking']='Use the salon’s appointment request. Bring a separate carrier for each cat.'
        if k=='56':v['booking']='Existing clients only. Text 431-446-5809.'
        if k=='152':v['booking']='Choose Cat Groom on the request page or call 204-219-8740. Confirm the duration directly.'
        for o in m['offers']:
            group={'bath':'bath','wash':'bath','nails':'nails'}.get(o['service'],'coat')
            if group not in v['groups']:v['groups'].append(group)

def finder_record(k,v):
    if v['review_status']=='chain_confirmation':return {'offers':[],'date':'2026-12-10','source':v['sources'][0]}
    if k in MENUS:return {t:x for t,x in MENUS[k].items() if t!='changes'}
    setting=next((t for t,ids in PLACES.items() if k in ids),'')
    offers=[asdict(unknown(t,SERVICES[t],setting)) for t,ids in TAGS.items() if k in ids.split()]
    d=dict(offers=offers,setting=setting,catOnly=k in CAT_SALONS,source=v['sources'][0],date='2026-12-10',
           note=v['description'])
    handling={
        '326':'Describes one-to-one grooming without scruffing.',
        '597':'Describes quiet tools and calm handling. Ask whether a boarding stay is required.',
        '716':'The salon describes gentle grooming in a cat-only space and uses an enclosed dryer.',
        '742':'A quiet room is offered for feline appointments.',
        '949':'Quiet cat times are available on request. Ask the salon when these can be arranged.'}
    if k in handling:d['handling']=handling[k]
    if k in ('597','716','742','949','198','617','435'):d['date']=CHECKED
    if k=='808':
        d.update(date=CHECKED,policy='The mobile provider excludes cats aged 15 and over. Ask about parking and cancellation terms.')
    if v.get('booking_url') and v.get('booking_label') not in (None,'Read provider service information','Check branch service information'):
        d.update(book=v['booking_url'],label=v['booking_label'])
    return d
