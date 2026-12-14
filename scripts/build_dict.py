#!/usr/bin/env python3
"""Build static gzip-friendly local dictionary and starter pack JSON files.

Usage:
    python scripts/build_dict.py
    python scripts/build_dict.py --pretty
    python scripts/build_dict.py --extra custom_words.json
    python scripts/build_dict.py --wiktionary-jsonl raw-wiktextract-data.jsonl
"""

from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = ROOT_DIR / "public" / "data"

# Entry tuple/dict helper:
# (word, ipa, [(pos, [definitions], example), ...])
RawSense = tuple[str, list[str], str]
RawEntry = tuple[str, str, list[RawSense]]

PACK_DEFINITIONS: list[dict[str, Any]] = [
    {
        "id": "charles-dickens",
        "title": "Charles Dickens",
        "category": "author",
        "subtitle": "Victorian Realism · Great Expectations & Bleak House",
        "description": "Pecuniary, lugubrious, and unmistakably Victorian vocabulary drawn from Dickens's London.",
        "deckName": "Vocab-to-Anki::Charles Dickens",
        "accent": "#2c4a7c",
        "tags": ["dickens", "victorian", "literature"],
        "entries": [
            ("pecuniary", "/pɪˈkjuː.ni.ɛr.i/", [("adjective", ["Relating to or consisting of money."], "Mr. Micawber was perpetually entangled in pecuniary embarrassments.")]),
            ("lugubrious", "/lʊˈɡuː.bri.əs/", [("adjective", ["Looking or sounding dismal, mournful, or exaggeratedly gloomy."], "A lugubrious clerk sat hunched beneath the flickering gaslight of Chancery.")]),
            ("parsimonious", "/ˌpɑːr.sɪˈmoʊ.ni.əs/", [("adjective", ["Unwilling to spend money or use resources; stingy or frugal to a fault."], "Scrooge's parsimonious counting-house grew colder with every December dusk.")]),
            ("squalid", "/ˈskwɒl.ɪd/", [("adjective", ["Extremely dirty and unpleasant, especially as a result of poverty or neglect.", "Morally repulsive or sordid."], "Narrow, squalid alleys wound behind the riverfront warehouses.")]),
            ("magnanimous", "/mæɡˈnæn.ɪ.məs/", [("adjective", ["Generous or forgiving, especially toward a rival or less powerful person."], "Joe Gargery remained magnanimous even when Pip grew ashamed of the forge.")]),
            ("obsequious", "/əbˈsiː.kwi.əs/", [("adjective", ["Obedient or attentive to an excessive or servile degree."], "Uriah Heep clasped his damp hands with an obsequious bow.")]),
            ("ostentatious", "/ˌɒs.tɛnˈteɪ.ʃəs/", [("adjective", ["Characterized by vulgar or pretentious display; designed to impress or attract notice."], "Bounderby boasted of his origins in an ostentatious show of self-made pride.")]),
            ("pernicious", "/pərˈnɪʃ.əs/", [("adjective", ["Having a harmful effect, especially in a gradual or subtle way."], "The endless Chancery suit exerted a pernicious toll on every hopeful heir.")]),
            ("insolent", "/ˈɪn.sə.lənt/", [("adjective", ["Showing a rude and arrogant lack of respect."], "Estella regarded the apprentice with an insolent lift of her chin.")]),
            ("benevolent", "/bəˈnɛv.ə.lənt/", [("adjective", ["Well meaning and kindly; disposed to do good."], "Mr. Brownlow looked upon the pale boy with a benevolent smile.")]),
            ("avarice", "/ˈæv.ər.ɪs/", [("noun", ["Extreme greed for wealth or material gain."], "Avarice hardened every line of the miser's ledger and face.")]),
            ("penury", "/ˈpɛn.jʊ.ri/", [("noun", ["Extreme poverty; destitution."], "Debtors in the Marshalsea endured quiet penury behind barred windows.")]),
            ("melancholy", "/ˈmɛl.ən.kɒl.i/", [("noun", ["A feeling of pensive sadness, typically with no obvious cause."], "Autumn fog settled over the marshes with a lingering melancholy."), ("adjective", ["Sad, gloomy, or depressed."], "The ruined banquet hall wore a melancholy stillness.")]),
            ("dilapidated", "/dɪˈlæp.ɪ.deɪ.tɪd/", [("adjective", ["In a state of disrepair or ruin as a result of age or neglect."], "Satis House stood dilapidated behind rusted iron gates.")]),
            ("supercilious", "/ˌsuː.pərˈsɪl.i.əs/", [("adjective", ["Behaving or looking as though one thinks one is superior to others."], "Mr. Pocket's relatives offered Pip only supercilious glances across the parlor.")]),
            ("indignant", "/ɪnˈdɪɡ.nənt/", [("adjective", ["Feeling or showing anger or annoyance at what is perceived as unfair treatment."], "Mrs. Joe grew indignant whenever her apron strings were questioned.")]),
            ("prodigious", "/prəˈdɪdʒ.əs/", [("adjective", ["Remarkably or impressively great in extent, size, or degree."], "Wemmick's portable property required prodigious ingenuity to conceal.")]),
            ("morose", "/məˈroʊs/", [("adjective", ["Sullen, ill-tempered, and gloomy."], "Orlick lingered by the forge fires in a morose silence.")]),
            ("remonstrate", "/rɪˈmɒn.streɪt/", [("verb", ["To make a forcefully reproachful protest."], "Herbert ventured to remonstrate gently against his friend's reckless spending.")]),
            ("venerable", "/ˈvɛn.ər.ə.bəl/", [("adjective", ["Accorded a great deal of respect, especially because of age, wisdom, or character."], "The venerable walls of Westminster echoed with centuries of dusty precedent.")]),
            ("churlish", "/ˈtʃɜːr.lɪʃ/", [("adjective", ["Rude in a mean-spirited and surly way."], "It seemed churlish to refuse hospitality beside a blazing hearth.")]),
            ("munificent", "/mjuːˈnɪf.ɪ.sənt/", [("adjective", ["Larger or more generous than is usual or necessary."], "The benefactor's munificent allowance transformed Pip's lodgings overnight.")]),
            ("taciturn", "/ˈtæs.ɪ.tɜːrn/", [("adjective", ["Reserved or uncommunicative in speech; saying little."], "Mr. Jaggers remained taciturn, biting his forefinger as he weighed every plea.")]),
            ("clamorous", "/ˈklæm.ər.əs/", [("adjective", ["Making a loud and confused noise; expressing demands insistently."], "A clamorous crowd surged past the coaching inn at dawn.")]),
            ("implacable", "/ɪmˈplæk.ə.bəl/", [("adjective", ["Relentless; unable to be placated or appeased."], "Madame Defarge knitted on with implacable resolve.")]),
            ("despondent", "/dɪˈspɒn.dənt/", [("adjective", ["In low spirits from loss of hope or courage."], "After the verdict, the defendant sank into a despondent hush.")]),
            ("impecunious", "/ˌɪm.pɪˈkjuː.ni.əs/", [("adjective", ["Having little or no money; penniless."], "An impecunious gentleman still polished his boots before calling in society.")]),
            ("capricious", "/kəˈprɪʃ.əs/", [("adjective", ["Given to sudden and unaccountable changes of mood or behavior."], "Fortune proved as capricious as the shifting Thames tide.")]),
            ("arduous", "/ˈɑːr.dʒu.əs/", [("adjective", ["Involving or requiring strenuous effort; difficult and tiring."], "The coach endured an arduous climb up the sleet-swept Dover road.")]),
            ("sagacious", "/səˈɡeɪ.ʃəs/", [("adjective", ["Having or showing keen mental discernment and good judgment; wise."], "A sagacious magistrate spotted the contradiction in the witness's alibi.")]),
        ],
    },
    {
        "id": "oscar-wilde",
        "title": "Oscar Wilde",
        "category": "author",
        "subtitle": "Aestheticism & Wit · Dorian Gray & Earnest",
        "description": "Epigrammatic, decadent, and razor-sharp vocabulary from Wilde's drawing-room comedies and prose.",
        "deckName": "Vocab-to-Anki::Oscar Wilde",
        "accent": "#6b3a5b",
        "tags": ["wilde", "aestheticism", "literature"],
        "entries": [
            ("epigram", "/ˈɛp.ɪ.ɡræm/", [("noun", ["A pithy saying or remark expressing an idea in a clever and amusing way."], "Lord Henry seasoned every dinner party with a polished epigram.")]),
            ("hedonism", "/ˈhiː.də.nɪz.əm/", [("noun", ["The pursuit of pleasure; sensual self-indulgence as the highest good."], "Dorian embraced a refined hedonism masked by flawless manners.")]),
            ("cynical", "/ˈsɪn.ɪ.kəl/", [("adjective", ["Believing that people are motivated purely by self-interest; distrustful of sincerity."], "Lady Bracknell dismissed romance with a brisk, cynical eyebrow.")]),
            ("frivolous", "/ˈfrɪv.ə.ləs/", [("adjective", ["Not having any serious purpose or value; carefree and superficial."], "Algernon treated every serious engagement as delightfully frivolous.")]),
            ("fastidious", "/fæˈstɪd.i.əs/", [("adjective", ["Very attentive to and concerned about accuracy and detail; hard to please."], "He adjusted his gardenia with the fastidious care of a dandy.")]),
            ("languid", "/ˈlæŋ.ɡwɪd/", [("adjective", ["Displaying or having a disinclination for physical exertion or effort; slow and relaxed."], "Lord Henry spoke in a languid drawl from the silk divan.")]),
            ("sardonic", "/sɑːrˈdɒn.ɪk/", [("adjective", ["Grimly mocking or cynical."], "A sardonic smile flickered across the portrait's painted lips.")]),
            ("decadence", "/ˈdɛk.ə.dəns/", [("noun", ["Moral or cultural decline as characterized by excessive indulgence in pleasure or luxury."], "Velvet draperies and rare perfumes evoked an atmosphere of gilded decadence.")]),
            ("affectation", "/ˌæf.ɛkˈteɪ.ʃən/", [("noun", ["Behavior, speech, or writing that is artificial and designed to impress."], "Genuine charm vanishes the moment affectation enters the drawing room.")]),
            ("banal", "/bəˈnɑːl/", [("adjective", ["So lacking in originality as to be obvious and boring."], "Nothing distressed him more than a banal compliment.")]),
            ("paradox", "/ˈpær.ə.dɒks/", [("noun", ["A seemingly absurd or self-contradictory statement that may nonetheless prove true."], "Wilde delighted in turning conventional wisdom inside out through paradox.")]),
            ("impertinent", "/ɪmˈpɜːr.tɪ.nənt/", [("adjective", ["Not showing proper respect; rude or saucy.", "Not pertinent to a particular matter; irrelevant."], "Jack feared his ward's questions were growing charmingly impertinent.")]),
            ("scrupulous", "/ˈskruː.pjʊ.ləs/", [("adjective", ["Diligent, thorough, and extremely attentive to details.", "Having moral integrity; acting in strict regard for what is right."], "Even his lies were crafted with scrupulous symmetry.")]),
            ("eloquent", "/ˈɛl.ə.kwənt/", [("adjective", ["Fluent or persuasive in speaking or writing."], "Silence, he claimed, could be more eloquent than a three-volume novel.")]),
            ("nonchalant", "/ˌnɒn.ʃəˈlɑːnt/", [("adjective", ["Feeling or appearing casually calm and relaxed; unconcerned."], "With a nonchalant wave of his cigarette case, he dodged the scandal.")]),
            ("ennui", "/ɒnˈwiː/", [("noun", ["A feeling of listlessness and dissatisfaction arising from a lack of occupation or excitement."], "Golden youth could scarcely shield the clubmen from fashionable ennui.")]),
            ("exquisite", "/ɪkˈskwɪz.ɪt/", [("adjective", ["Extremely beautiful and delicate.", "Intensely felt."], "Basil stared at the exquisite brushwork he dared not exhibit.")]),
            ("superficial", "/ˌsuː.pərˈfɪʃ.əl/", [("adjective", ["Existing or occurring at or on the surface.", "Lacking depth of character or understanding."], "Only superficial people, Wilde quipped, refuse to judge by appearances.")]),
            ("flippant", "/ˈflɪp.ənt/", [("adjective", ["Not showing a serious or respectful attitude."], "Her flippant reply concealed a surprisingly tender heart.")]),
            ("duplicity", "/djuːˈplɪs.ɪ.ti/", [("noun", ["Deceitfulness; double-dealing."], "Living a double life in town and country required effortless duplicity.")]),
            ("urbane", "/ɜːrˈbeɪn/", [("adjective", ["Suave, courteous, and refined in manner."], "An urbane host rescues the dullest tea party from ruin.")]),
            ("aesthetic", "/ɛsˈθɛt.ɪk/", [("adjective", ["Concerned with beauty or the appreciation of beauty."], "Every teacup and curtain obeyed his strict aesthetic creed."), ("noun", ["A set of principles underlying the work of a particular artist or artistic movement."], "The Pre-Raphaelite aesthetic shaped his early rooms.")]),
            ("melodramatic", "/ˌmɛl.ə.drəˈmæt.ɪk/", [("adjective", ["Characteristic of melodrama, especially in being exaggerated or overemotional."], "She delivered the ultimatum in a delightfully melodramatic whisper.")]),
            ("candor", "/ˈkæn.dər/", [("noun", ["The quality of being open and honest in expression; frankness."], "Such brutal candor was rarely permitted before five o'clock tea.")]),
            ("fastuous", "/ˈfæs.tʃu.əs/", [("adjective", ["Ostentatiously proud, haughty, or showy."], "The duke maintained a fastuous household of marble halls and powdered footmen.")]),
            ("disdain", "/dɪsˈdeɪn/", [("noun", ["The feeling that someone or something is unworthy of one's consideration or respect."], "He surveyed the provincial fashions with polite disdain."), ("verb", ["To consider to be unworthy of one's consideration."], "She disdained to answer so clumsy a rumor.")]),
            ("sophistry", "/ˈsɒf.ɪ.stri/", [("noun", ["The use of clever but false arguments, especially with the intention of deceiving."], "His sparkling sophistry dazzled listeners before they noticed the flaw.")]),
            ("insouciant", "/ɪnˈsuː.si.ənt/", [("adjective", ["Showing a casual lack of concern; indifferent."], "An insouciant shrug dismissed debts and critics alike.")]),
            ("witticism", "/ˈwɪt.ɪ.sɪz.əm/", [("noun", ["A witty remark."], "Every guest scribbled down his sharpest witticism on a dinner card.")]),
            ("imperious", "/ɪmˈpɪr.i.əs/", [("adjective", ["Assuming power or authority without justification; arrogant and domineering."], "Lady Bracknell's imperious lorgnette silenced the entire conservatory.")]),
        ],
    },
    {
        "id": "shakespeare",
        "title": "William Shakespeare",
        "category": "author",
        "subtitle": "Early Modern Drama · Hamlet, Macbeth & The Tempest",
        "description": "Rhetorical, tragic, and poetic vocabulary central to Shakespeare's plays and sonnets.",
        "deckName": "Vocab-to-Anki::William Shakespeare",
        "accent": "#7c3f2c",
        "tags": ["shakespeare", "drama", "early-modern"],
        "entries": [
            ("equivocate", "/ɪˈkwɪv.ə.keɪt/", [("verb", ["To use ambiguous language so as to conceal the truth or avoid committing oneself."], "The porter warned that no knave could equivocate his way past heaven's gate.")]),
            ("usurp", "/juːˈzɜːrp/", [("verb", ["To take a position of power or importance illegally or by force."], "Ambition tempted Macbeth to usurp the Scottish crown.")]),
            ("perjury", "/ˈpɜːr.dʒər.i/", [("noun", ["The offense of willfully telling an untruth in a court after having taken an oath."], "Broken vows weighed upon the conspirators like gilded perjury.")]),
            ("visage", "/ˈvɪz.ɪdʒ/", [("noun", ["A person's face, with reference to the form or proportions of the features."], "Pale fear altered the sentry's visage beneath the Elsinore moon.")]),
            ("soliloquy", "/səˈlɪl.ə.kwi/", [("noun", ["An act of speaking one's thoughts aloud when by oneself or regardless of hearers, especially in a play."], "Hamlet's famous soliloquy weighs action against quiet oblivion.")]),
            ("hubris", "/ˈhjuː.brɪs/", [("noun", ["Excessive pride or self-confidence that leads to downfall."], "Blind hubris kept the king deaf to his counselor's plain warning.")]),
            ("perfidious", "/pərˈfɪd.i.əs/", [("adjective", ["Deceitful and untrustworthy."], "Prospero recounted how a perfidious brother cast him adrift.")]),
            ("tempestuous", "/tɛmˈpɛs.tʃu.əs/", [("adjective", ["Characterized by strong and turbulent or conflicting emotion.", "Very stormy."], "A tempestuous sea dashed the royal vessel against enchanted reefs.")]),
            ("banish", "/ˈbæn.ɪʃ/", [("verb", ["To send someone away from a country or place as an official punishment.", "To drive away or dispel from one's mind."], "The duke chose to banish his rival rather than spill kindred blood.")]),
            ("valiant", "/ˈvæl.jənt/", [("adjective", ["Possessing or showing courage or determination."], "Reports of the valiant captain reached the royal camp before nightfall.")]),
            ("chaste", "/tʃeɪst/", [("adjective", ["Pure, modest, and free from obscenity or adornment."], "The sonnet praised a chaste devotion untouched by fleeting fashion.")]),
            ("feign", "/feɪn/", [("verb", ["To pretend to be affected by a feeling, state, or injury."], "Hamlet resolved to feign madness while testing the king's conscience.")]),
            ("sovereign", "/ˈsɒv.rɪn/", [("noun", ["A supreme ruler, especially a monarch."], "Every subject bowed as the sovereign entered the great hall."), ("adjective", ["Possessing supreme or ultimate power.", "Most effective or potent."], "Sleep acts as a sovereign balm for a wounded mind.")]),
            ("lament", "/ləˈmɛnt/", [("noun", ["A passionate expression of grief or sorrow."], "A solemn lament rose from the battlements at daybreak."), ("verb", ["To mourn or express sorrow passionately."], "The chorus gathered to lament a fallen house.")]),
            ("wrath", "/ræθ/", [("noun", ["Extreme anger; fury."], "A king's sudden wrath leaves little room for second counsel.")]),
            ("gallant", "/ˈɡæl.ənt/", [("adjective", ["Brave, spirited, and noble-minded.", "Chivalrously attentive to others."], "Gallant horsemen rode into the mist at Agincourt.")]),
            ("treachery", "/ˈtrɛtʃ.ər.i/", [("noun", ["Betrayal of trust; deceptive action or nature."], "Smiling courtiers hid dark treachery beneath embroidered sleeves.")]),
            ("omen", "/ˈoʊ.mən/", [("noun", ["An event regarded as a portent of good or evil."], "Owls shrieking at noon were read as a grim omen.")]),
            ("reckon", "/ˈrɛk.ən/", [("verb", ["To calculate or count.", "To consider or regard in a specified way."], "Foolish generals seldom reckon the cost of winter sieges.")]),
            ("recompense", "/ˈrɛk.əm.pɛns/", [("noun", ["Compensation or reward given for loss, injury, or effort."], "No gold could serve as recompense for a shattered realm."), ("verb", ["To make amends or repay for loss or service."], "The duke vowed to recompense his faithful servant.")]),
            ("mirth", "/mɜːrθ/", [("noun", ["Amusement, especially as expressed in laughter."], "Twelfth Night revels filled the courtyard with music and mirth.")]),
            ("vex", "/vɛks/", [("verb", ["To make someone feel annoyed, frustrated, or worried."], "Unquiet dreams continued to vex the usurper's pillow.")]),
            ("constancy", "/ˈkɒn.stən.si/", [("noun", ["The quality of being faithful and dependable; steadfastness."], "True love, the sonnet declares, is marked by unshaken constancy.")]),
            ("knave", "/neɪv/", [("noun", ["A dishonest or unscrupulous man; a rogue."], "No honest steward would trust such a smooth-tongued knave.")]),
            ("portent", "/ˈpɔːr.tɛnt/", [("noun", ["A sign or warning that something momentous or calamitous is likely to happen."], "Comets blazing above Rome seemed a fearful portent.")]),
            ("wretched", "/ˈrɛtʃ.ɪd/", [("adjective", ["In a very unhappy or unfortunate state.", "Of very poor quality."], "Out in the howling heath, the king pitied every wretched wanderer.")]),
            ("prudent", "/ˈpruː.dənt/", [("adjective", ["Acting with or showing care and thought for the future."], "A prudent counselor speaks truth softly before armies march.")]),
            ("counsel", "/ˈkaʊn.səl/", [("noun", ["Advice, especially that given formally."], "Youth often neglects the patient counsel of experience."), ("verb", ["To give advice to."], "Horatio tried to counsel caution at the edge of the cliff.")]),
            ("remorse", "/rɪˈmɔːrs/", [("noun", ["Deep regret or guilt for a wrong committed."], "Late remorse haunted the silent corridors after midnight.")]),
            ("incarnadine", "/ɪnˈkɑːr.nə.daɪn/", [("verb", ["To color crimson or blood-red."], "Guilt threatened to incarnadine the multitudinous seas.")]),
        ],
    },
    {
        "id": "grade-5-6",
        "title": "Grade 5–6 Vocabulary",
        "category": "grade",
        "subtitle": "Upper Elementary · Core Academic & Reading Readiness",
        "description": "High-utility words for 5th and 6th grade readers building fluency across fiction, science, and history.",
        "deckName": "Vocab-to-Anki::Grade 5-6",
        "accent": "#2d6a4f",
        "tags": ["grade-5-6", "academic", "foundational"],
        "entries": [
            ("abundant", "/əˈbʌn.dənt/", [("adjective", ["Existing or available in large quantities; plentiful."], "After the spring rains, wildflowers were abundant across the meadow.")]),
            ("accurate", "/ˈæk.jʊ.rət/", [("adjective", ["Correct in all details; exact."], "Double-checking your measurements keeps the science log accurate.")]),
            ("adapt", "/əˈdæpt/", [("verb", ["To adjust to new conditions or a new environment.", "To modify for a new use."], "Arctic foxes adapt to winter by growing thick white fur.")]),
            ("analyze", "/ˈæn.ə.laɪz/", [("verb", ["To examine methodically and in detail in order to explain and interpret."], "We will analyze the water samples before writing our lab report.")]),
            ("ancient", "/ˈeɪn.ʃənt/", [("adjective", ["Belonging to the very distant past and no longer in existence."], "Archaeologists uncovered pottery from an ancient river settlement.")]),
            ("anxious", "/ˈæŋk.ʃəs/", [("adjective", ["Experiencing worry, unease, or nervousness.", "Eager or wanting something very much."], "She felt anxious before stepping onto the auditorium stage.")]),
            ("brilliant", "/ˈbrɪl.jənt/", [("adjective", ["Very bright and radiant.", "Exceptionally clever or talented."], "A brilliant streak of meteor light crossed the northern sky.")]),
            ("cautious", "/ˈkɔː.ʃəs/", [("adjective", ["Careful to avoid potential problems or dangers."], "The hiker took cautious steps along the wet granite trail.")]),
            ("clarify", "/ˈklær.ɪ.faɪ/", [("verb", ["To make a statement or situation less confused and more clearly comprehensible."], "A labeled diagram helped clarify how the water cycle works.")]),
            ("combine", "/kəmˈbaɪn/", [("verb", ["To unite or merge to form a single unit or substance."], "Combine the dry ingredients before folding in the berries.")]),
            ("compare", "/kəmˈpɛər/", [("verb", ["To estimate, measure, or note the similarity or dissimilarity between two things."], "Compare the two maps to see how the coastline shifted.")]),
            ("concentrate", "/ˈkɒn.sən.treɪt/", [("verb", ["To focus all one's attention or mental effort on a particular activity."], "Quiet music helped him concentrate on his geometry homework.")]),
            ("conclude", "/kənˈkluːd/", [("verb", ["To bring something to an end.", "To arrive at a judgment or opinion by reasoning."], "From the fossil tracks, scientists can conclude the herd traveled together.")]),
            ("confident", "/ˈkɒn.fɪ.dənt/", [("adjective", ["Feeling or showing certainty about something or oneself."], "Weeks of rehearsal made the violinists confident on concert night.")]),
            ("curious", "/ˈkjʊər.i.əs/", [("adjective", ["Eager to know or learn something.", "Strange; unusual."], "Curious about the locked attic trunk, she searched for its brass key.")]),
            ("demonstrate", "/ˈdɛm.ən.streɪt/", [("verb", ["To clearly show the existence or truth of something by giving proof or evidence.", "To give a practical exhibition and explanation."], "The coach will demonstrate the safest way to pass the ball.")]),
            ("describe", "/dɪˈskraɪb/", [("verb", ["To give an account in words of someone or something, including relevant characteristics."], "Use vivid sensory details to describe the bustling harbor.")]),
            ("diligent", "/ˈdɪl.ɪ.dʒənt/", [("adjective", ["Having or showing care and conscientiousness in one's work or duties."], "Diligent note-taking turned a difficult chapter into an easy review.")]),
            ("eager", "/ˈiː.ɡər/", [("adjective", ["Wanting to do or have something very much; keenly expectant."], "The fifth-graders were eager to launch their solar-powered model cars.")]),
            ("enormous", "/ɪˈnɔːr.məs/", [("adjective", ["Very large in size, quantity, or extent."], "An enormous oak tree shaded the entire school courtyard.")]),
            ("essential", "/ɪˈsɛn.ʃəl/", [("adjective", ["Absolutely necessary; extremely important."], "Clean drinking water is essential for every expedition.")]),
            ("evaluate", "/ɪˈvæl.ju.eɪt/", [("verb", ["To form an idea of the amount, number, or value of; assess."], "Judges will evaluate each robotics project on creativity and reliability.")]),
            ("fragile", "/ˈfrædʒ.aɪl/", [("adjective", ["Easily broken, shattered, or damaged."], "Pack the fragile glass slides in foam before the field trip.")]),
            ("generous", "/ˈdʒɛn.ər.əs/", [("adjective", ["Showing a readiness to give more of something than is strictly necessary or expected."], "Neighbors made generous donations to rebuild the community library.")]),
            ("observe", "/əbˈzɜːrv/", [("verb", ["To notice or perceive something and register it as significant.", "To watch carefully."], "Use binoculars to observe how the ospreys build their nest.")]),
        ],
    },
    {
        "id": "grade-7-8",
        "title": "Grade 7–8 Vocabulary",
        "category": "grade",
        "subtitle": "Middle School · Analytical Reading & Argument",
        "description": "Essential middle-school words for interpreting evidence, character motivation, and informational texts.",
        "deckName": "Vocab-to-Anki::Grade 7-8",
        "accent": "#2d6a8e",
        "tags": ["grade-7-8", "academic", "middle-school"],
        "entries": [
            ("adversity", "/ədˈvɜːr.sɪ.ti/", [("noun", ["Difficulties or misfortune; a difficult or unlucky situation."], "The crew showed remarkable teamwork in the face of winter adversity.")]),
            ("ambiguous", "/æmˈbɪɡ.ju.əs/", [("adjective", ["Open to more than one interpretation; having a double meaning; unclear."], "The treaty's ambiguous wording sparked debate for decades.")]),
            ("articulate", "/ɑːrˈtɪk.jʊ.lɪt/", [("adjective", ["Having or showing the ability to speak fluently and coherently."], "An articulate spokesperson explained the proposal to the town council."), ("verb", ["To express an idea or feeling fluently and coherently."], "Try to articulate your thesis in one clear sentence.")]),
            ("assert", "/əˈsɜːrt/", [("verb", ["To state a fact or belief confidently and forcefully."], "The editorial asserts that green spaces cool city neighborhoods.")]),
            ("coherent", "/koʊˈhɪər.ənt/", [("adjective", ["Logical and consistent; easy to understand as a unified whole."], "Reordering the paragraphs gave her essay a coherent arc.")]),
            ("collaborate", "/kəˈlæb.ə.reɪt/", [("verb", ["To work jointly on an activity, especially to produce or create something."], "Historians and engineers will collaborate to restore the canal lock.")]),
            ("compassion", "/kəmˈpæʃ.ən/", [("noun", ["Sympathetic pity and concern for the sufferings or misfortunes of others."], "Her speech appealed to compassion rather than fear.")]),
            ("consequence", "/ˈkɒn.sɪ.kwəns/", [("noun", ["A result or effect of an action or condition.", "Importance or relevance."], "Every shortcut in bridge design carries a real-world consequence.")]),
            ("contemplate", "/ˈkɒn.tɛm.pleɪt/", [("verb", ["To look thoughtfully for a long time at.", "To think deeply and at length."], "He paused on the pier to contemplate the next chapter of his life.")]),
            ("contrast", "/ˈkɒn.trɑːst/", [("noun", ["The state of being strikingly different from something else."], "The bright brass dome stood in sharp contrast to the slate sky."), ("verb", ["To compare in such a way as to emphasize differences."], "Contrast the narrator's tone in the first and final chapters.")]),
            ("credible", "/ˈkrɛd.ɪ.bəl/", [("adjective", ["Able to be believed; convincing and trustworthy."], "Cite at least two credible primary sources to back up your claim.")]),
            ("deduce", "/dɪˈdjuːs/", [("verb", ["To arrive at a fact or conclusion by reasoning; draw as a logical conclusion."], "From the charred timbers, investigators could deduce where the spark began.")]),
            ("empathy", "/ˈɛm.pə.θi/", [("noun", ["The ability to understand and share the feelings of another."], "Reading diverse memoirs often deepens a reader's empathy.")]),
            ("emphasize", "/ˈɛm.fə.saɪz/", [("verb", ["To give special importance or prominence to something in speaking or writing."], "Italics help emphasize the turning point in her argument.")]),
            ("endure", "/ɪnˈdjʊər/", [("verb", ["To suffer something painful or difficult patiently.", "To remain in existence; last."], "Stone aqueducts can endure for centuries when built with care.")]),
            ("evident", "/ˈɛv.ɪ.dənt/", [("adjective", ["Plain or obvious; clearly seen or understood."], "Her relief was evident the moment the test results arrived.")]),
            ("hypothesis", "/haɪˈpɒθ.ə.sɪs/", [("noun", ["A proposed explanation made on the basis of limited evidence as a starting point for investigation."], "Our hypothesis predicted that shaded seedlings would grow taller stems.")]),
            ("infer", "/ɪnˈfɜːr/", [("verb", ["To deduce or conclude information from evidence and reasoning rather than explicit statements."], "Readers can infer his homesickness from the letters he keeps.")]),
            ("innovative", "/ˈɪn.ə.veɪ.tɪv/", [("adjective", ["Featuring new methods; advanced and original."], "The library launched an innovative seed-lending program.")]),
            ("integrity", "/ɪnˈtɛɡ.rɪ.ti/", [("noun", ["The quality of being honest and having strong moral principles.", "The state of being whole and undivided."], "Scientific integrity requires reporting unexpected results alongside successes.")]),
            ("justify", "/ˈdʒʌs.tɪ.faɪ/", [("verb", ["To show or prove to be right or reasonable."], "Use concrete data to justify your budget recommendation.")]),
            ("meticulous", "/məˈtɪk.jʊ.ləs/", [("adjective", ["Showing great attention to detail; very careful and precise."], "Watchmakers rely on meticulous calibration of tiny gears.")]),
            ("persuade", "/pərˈsweɪd/", [("verb", ["To cause someone to do or believe something through reasoning or argument."], "Clear examples can persuade even skeptical readers.")]),
            ("resilient", "/rɪˈzɪl.i.ənt/", [("adjective", ["Able to withstand or recover quickly from difficult conditions."], "Coastal marshes are resilient ecosystems when left undisturbed.")]),
            ("subtle", "/ˈsʌt.əl/", [("adjective", ["So delicate or precise as to be difficult to analyze or describe.", "Making use of clever and indirect methods."], "A subtle shift in lighting transformed the entire stage scene.")]),
        ],
    },
    {
        "id": "grade-9-10",
        "title": "Grade 9–10 Vocabulary",
        "category": "grade",
        "subtitle": "Early High School · Rhetoric, Literature & Synthesis",
        "description": "High-frequency academic and rhetorical terms for 9th–10th grade essays, debates, and close reading.",
        "deckName": "Vocab-to-Anki::Grade 9-10",
        "accent": "#4a4e8c",
        "tags": ["grade-9-10", "rhetoric", "high-school"],
        "entries": [
            ("advocate", "/ˈæd.və.keɪt/", [("verb", ["To publicly recommend or support."], "Local students chose to advocate for safer bicycle lanes."), ("noun", ["A person who publicly supports or recommends a particular cause or policy."], "She became a tireless advocate for open public archives.")]),
            ("alleviate", "/əˈliː.vi.eɪt/", [("verb", ["To make suffering, deficiency, or a problem less severe."], "Shaded bus shelters help alleviate summer heat stress.")]),
            ("apathy", "/ˈæp.ə.θi/", [("noun", ["Lack of interest, enthusiasm, or concern."], "Youth organizers worked hard to overcome voter apathy.")]),
            ("arbitrary", "/ˈɑːr.bɪ.trɛr.i/", [("adjective", ["Based on random choice or personal whim rather than any reason or system."], "Without a clear rubric, grading can feel arbitrary.")]),
            ("augment", "/ɔːɡˈmɛnt/", [("verb", ["To make something greater by adding to it; increase."], "Interactive charts augment the written historical summary.")]),
            ("austere", "/ɔːˈstɪər/", [("adjective", ["Severe or strict in manner, attitude, or appearance.", "Having no comforts or luxuries; plain."], "The monastery's austere stone courtyard invited quiet reflection.")]),
            ("catalyst", "/ˈkæt.əl.ɪst/", [("noun", ["A substance that increases the rate of a chemical reaction.", "A person or event that precipitates major change."], "The invention of movable type acted as a catalyst for literacy.")]),
            ("circumspect", "/ˈsɜːr.kəm.spɛkt/", [("adjective", ["Wary and unwilling to take risks; cautious."], "Diplomats remained circumspect before the joint statement was finalized.")]),
            ("complacent", "/kəmˈpleɪ.sənt/", [("adjective", ["Showing smug or uncritical satisfaction with oneself or one's achievements."], "An early lead made the defense complacent in the final quarter.")]),
            ("corroborate", "/kəˈrɒb.ə.reɪt/", [("verb", ["To confirm or give support to a statement, theory, or finding."], "Tree-ring data helped corroborate the drought chronicle.")]),
            ("cynicism", "/ˈsɪn.ɪ.sɪz.əm/", [("noun", ["An inclination to believe that people are motivated purely by self-interest; skepticism."], "Years of broken promises bred cynicism among commuters.")]),
            ("deference", "/ˈdɛf.ər.əns/", [("noun", ["Humble submission and respect."], "In deference to the elders, everyone waited until they were seated.")]),
            ("discrepancy", "/dɪˈskrɛp.ən.si/", [("noun", ["An illogical or surprising lack of compatibility or similarity between two or more facts."], "An audit uncovered a glaring discrepancy between the two ledgers.")]),
            ("disparate", "/ˈdɪs.pər.ɪt/", [("adjective", ["Essentially different in kind; not allowing comparison."], "The museum weaves disparate traditions into one compelling exhibit.")]),
            ("eloquence", "/ˈɛl.ə.kwəns/", [("noun", ["Fluent or persuasive speaking or writing."], "Her closing argument carried quiet eloquence without raising a shout.")]),
            ("emulate", "/ˈɛm.jʊ.leɪt/", [("verb", ["To match or surpass a person or achievement, typically by imitation."], "Young composers often emulate classical quartets before finding their voice.")]),
            ("ephemeral", "/ɪˈfɛm.ər.əl/", [("adjective", ["Lasting for a very short time; transitory."], "Fame on social feeds often proves as ephemeral as morning frost.")]),
            ("exacerbate", "/ɪɡˈzæs.ər.beɪt/", [("verb", ["To make a problem, bad situation, or negative feeling worse."], "Paving over floodplains can exacerbate seasonal flash flooding.")]),
            ("exemplify", "/ɪɡˈzɛm.plɪ.faɪ/", [("verb", ["To be a typical example of; illustrate by giving an example."], "These three letters exemplify the shift in wartime morale.")]),
            ("mitigate", "/ˈmɪt.ɪ.ɡeɪt/", [("verb", ["To make less severe, serious, or painful."], "Double-paned windows help mitigate street noise in urban apartments.")]),
            ("nuance", "/ˈnjuː.ɑːns/", [("noun", ["A subtle difference in or shade of meaning, expression, or sound."], "Good translation preserves both literal sense and emotional nuance.")]),
            ("pragmatic", "/præɡˈmæt.ɪk/", [("adjective", ["Dealing with things sensibly and realistically in a way based on practical rather than theoretical considerations."], "The committee adopted a pragmatic schedule that fit the budget.")]),
            ("scrutinize", "/ˈskruː.tɪ.naɪz/", [("verb", ["To examine or inspect closely and thoroughly."], "Reviewers scrutinize every footnote before publishing the study.")]),
            ("tenacious", "/təˈneɪ.ʃəs/", [("adjective", ["Tending to keep a firm hold of something; clinging or persistent."], "Tenacious ivy roots anchored themselves in the mortar.")]),
            ("vindicate", "/ˈvɪn.dɪ.keɪt/", [("verb", ["To clear someone of blame or suspicion.", "To show or prove to be right, reasonable, or justified."], "Newly released archives helped vindicate the whistleblower's account.")]),
        ],
    },
    {
        "id": "grade-11-12",
        "title": "Grade 11–12 Vocabulary",
        "category": "grade",
        "subtitle": "Upper High School & AP · Nuanced Seminar Lexicon",
        "description": "Precision vocabulary for AP seminars, university essays, and dense literary/philosophical prose.",
        "deckName": "Vocab-to-Anki::Grade 11-12",
        "accent": "#5b3e7c",
        "tags": ["grade-11-12", "ap-seminar", "college-prep"],
        "entries": [
            ("aberration", "/ˌæb.əˈreɪ.ʃən/", [("noun", ["A departure from what is normal, usual, or expected, typically an unwelcome one."], "The unseasonable April blizzard proved a brief climatic aberration.")]),
            ("acrimony", "/ˈæk.rɪ.moʊ.ni/", [("noun", ["Bitterness or ill feeling in speech or behavior."], "Decades later, the former partners met without a trace of acrimony.")]),
            ("alacrity", "/əˈlæk.rɪ.ti/", [("noun", ["Brisk and cheerful readiness."], "She accepted the fellowship with quiet alacrity.")]),
            ("anachronism", "/əˈnæk.rə.nɪz.əm/", [("noun", ["A thing belonging or appropriate to a period other than that in which it exists."], "A wristwatch in a Roman tragedy is a glaring anachronism.")]),
            ("antithesis", "/ænˈtɪθ.ə.sɪs/", [("noun", ["A person or thing that is the direct opposite of someone or something else."], "His patient craftsmanship stood as the antithesis of disposable fashion.")]),
            ("assiduous", "/əˈsɪdʒ.u.əs/", [("adjective", ["Showing great care and perseverance."], "Assiduous archival work uncovered three forgotten letters.")]),
            ("axiom", "/ˈæk.si.əm/", [("noun", ["A statement or proposition which is regarded as being established, accepted, or self-evidently true."], "It became an axiom of the studio that clarity precedes ornament.")]),
            ("cacophony", "/kəˈkɒf.ə.ni/", [("noun", ["A harsh, discordant mixture of sounds."], "At rush hour, horns and sirens blended into an exhausting cacophony.")]),
            ("chicanery", "/ʃɪˈkeɪ.nər.i/", [("noun", ["The use of trickery to achieve a political, financial, or legal purpose."], "Forensic accountants exposed years of quiet financial chicanery.")]),
            ("cogent", "/ˈkoʊ.dʒənt/", [("adjective", ["Clear, logical, and convincing."], "She presented a cogent defense of public transit investment.")]),
            ("conundrum", "/kəˈnʌn.drəm/", [("noun", ["A confusing and difficult problem or question."], "Balancing privacy with open data remains a modern policy conundrum.")]),
            ("dichotomy", "/daɪˈkɒt.ə.mi/", [("noun", ["A division or contrast between two things that are represented as being opposed or entirely different."], "The essay questions the rigid dichotomy between art and science.")]),
            ("didactic", "/daɪˈdæk.tɪk/", [("adjective", ["Intended to teach, particularly in having moral instruction as an ulterior motive."], "The novel avoids a heavy didactic tone, letting characters speak for themselves.")]),
            ("disseminate", "/dɪˈsɛm.ɪ.neɪt/", [("verb", ["To spread information or ideas widely."], "Open-access journals disseminate research far beyond campus walls.")]),
            ("ebullient", "/ɪˈbʌl.jənt/", [("adjective", ["Cheerful and full of energy."], "An ebullient conductor lifted the orchestra through the finale.")]),
            ("eclectic", "/ɪˈklɛk.tɪk/", [("adjective", ["Deriving ideas, style, or taste from a broad and diverse range of sources."], "Her bookshelf held an eclectic mix of botany, jazz history, and poetry.")]),
            ("equanimity", "/ˌiː.kwəˈnɪm.ɪ.ti/", [("noun", ["Mental calmness, composure, and evenness of temper, especially in a difficult situation."], "The pilot handled the sudden turbulence with remarkable equanimity.")]),
            ("esoteric", "/ˌɛs.əˈtɛr.ɪk/", [("adjective", ["Intended for or likely to be understood by only a small number of people with specialized knowledge."], "What once seemed esoteric mathematics now powers everyday encryption.")]),
            ("iconoclast", "/aɪˈkɒn.ə.klæst/", [("noun", ["A person who attacks cherished beliefs or institutions."], "The young architect was celebrated as an iconoclast who challenged concrete monotony.")]),
            ("intransigent", "/ɪnˈtræn.sɪ.dʒənt/", [("adjective", ["Unwilling or refusing to change one's views or to agree about something."], "Intransigent negotiators stalled the agreement until midnight.")]),
            ("juxtaposition", "/ˌdʒʌk.stə.pəˈzɪʃ.ən/", [("noun", ["The fact of two things being seen or placed close together with contrasting effect."], "The juxtaposition of neon signs and medieval stone startled visitors.")]),
            ("laconic", "/ləˈkɒn.ɪk/", [("adjective", ["Using very few words; concise to the point of seeming curt or mysterious."], "His laconic telegram read simply: 'Arrived. Safe. Begin tomorrow.'")]),
            ("ostensible", "/ɒˈstɛn.sɪ.bəl/", [("adjective", ["Stated or appearing to be true, but not necessarily so."], "The ostensible reason for the trip was research, though he longed for the coast.")]),
            ("ubiquitous", "/juːˈbɪk.wɪ.təs/", [("adjective", ["Present, appearing, or found everywhere."], "Smart sensors have become ubiquitous in modern weather stations.")]),
            ("verisimilitude", "/ˌvɛr.ɪ.sɪˈmɪl.ɪ.tjuːd/", [("noun", ["The appearance of being true or real."], "Period dialects and weathered props gave the film extraordinary verisimilitude.")]),
        ],
    },
]

# Additional 115+ common, literary, and academic English words so local-dict.json
# provides instant offline coverage well beyond the starter packs (~300+ entries).
EXTRA_LOCAL_ENTRIES: list[RawEntry] = [
    ("abate", "/əˈbeɪt/", [("verb", ["To become less intense or widespread.", "To reduce or remove something."], "By midnight the gale began to abate, leaving only a steady drizzle.")]),
    ("abdicate", "/ˈæb.dɪ.keɪt/", [("verb", ["To renounce one's throne.", "To fail to fulfill or undertake a responsibility."], "No leader should abdicate responsibility when hard choices arise.")]),
    ("abhor", "/əbˈhɔːr/", [("verb", ["To regard with disgust and hatred."], "She came to abhor empty flattery in public life.")]),
    ("acumen", "/ˈæk.jʊ.mən/", [("noun", ["The ability to make good judgments and quick decisions, typically in a particular domain."], "Her editorial acumen saved the journal during a lean decade.")]),
    ("adamant", "/ˈæd.ə.mənt/", [("adjective", ["Refusing to be persuaded or to change one's mind."], "The curator remained adamant that the fragile folio stay behind glass.")]),
    ("adroit", "/əˈdrɔɪt/", [("adjective", ["Clever or skillful in using the hands or mind."], "An adroit diplomat turned a tense deadlock into a working compromise.")]),
    ("aestheticism", "/ɛsˈθɛt.ɪ.sɪz.əm/", [("noun", ["Devotion to beauty and the arts above practical or moral considerations."], "Late-Victorian aestheticism championed art for art's sake.")]),
    ("affable", "/ˈæf.ə.bəl/", [("adjective", ["Friendly, good-natured, and easy to talk to."], "An affable bookseller welcomed every browsing student by name.")]),
    ("altruism", "/ˈæl.tru.ɪz.əm/", [("noun", ["The belief in or practice of disinterested and selfless concern for the well-being of others."], "True altruism asks for neither applause nor repayment.")]),
    ("amalgamate", "/əˈmæl.ɡə.meɪt/", [("verb", ["To combine or unite to form one organization or structure."], "Three neighborhood archives agreed to amalgamate into one digital collection.")]),
    ("ameliorate", "/əˈmiː.li.ə.reɪt/", [("verb", ["To make something bad or unsatisfactory better."], "Tree-lined avenues help ameliorate extreme urban temperatures.")]),
    ("amiable", "/ˈeɪ.mi.ə.bəl/", [("adjective", ["Having or displaying a friendly and pleasant manner."], "Mr. Bingley won the room with his amiable warmth.")]),
    ("anecdote", "/ˈæn.ɪk.doʊt/", [("noun", ["A short amusing or interesting story about a real incident or person."], "She opened the lecture with a vivid anecdote from her field notes.")]),
    ("anomaly", "/əˈnɒm.ə.li/", [("noun", ["Something that deviates from what is standard, normal, or expected."], "Astronomers investigated the faint anomaly in the star's orbit.")]),
    ("apocryphal", "/əˈpɒk.rɪ.fəl/", [("adjective", ["Of doubtful authenticity, although widely circulated as being true."], "The tale of Newton and the falling apple may be partly apocryphal.")]),
    ("appease", "/əˈpiːz/", [("verb", ["To pacify or placate someone by acceding to their demands."], "Half-measures rarely appease an outraged public for long.")]),
    ("arcane", "/ɑːrˈkeɪn/", [("adjective", ["Understood by few; mysterious or secret."], "The library catalog still uses arcane classification codes.")]),
    ("ardor", "/ˈɑːr.dər/", [("noun", ["Enthusiasm or passion."], "Age never dimmed her ardor for classical botany.")]),
    ("ascetic", "/əˈsɛt.ɪk/", [("adjective", ["Characterized by severe self-discipline and abstention from all forms of indulgence."], "He kept an ascetic study with only a wooden desk and two lamps.")]),
    ("astute", "/əˈstjuːt/", [("adjective", ["Having or showing an ability to accurately assess situations or people and turn this to one's advantage."], "An astute observer notices what goes unsaid in a room.")]),
    ("audacious", "/ɔːˈdeɪ.ʃəs/", [("adjective", ["Showing a willingness to take surprisingly bold risks.", "Showing an impudent lack of respect."], "Cross-country balloonists launched an audacious winter crossing.")]),
    ("auspicious", "/ɔːˈspɪʃ.əs/", [("adjective", ["Conducive to success; favorable."], "Clear skies provided an auspicious start to the observatory's opening night.")]),
    ("belie", "/bɪˈlaɪ/", [("verb", ["To fail to give a true notion or impression of something; disguise or contradict."], "His calm voice belied the urgency of the dispatch.")]),
    ("bellicose", "/ˈbɛl.ɪ.koʊs/", [("adjective", ["Demonstrating aggression and willingness to fight."], "Bellicose rhetoric drowned out quieter voices for negotiation.")]),
    ("benign", "/bɪˈnaɪn/", [("adjective", ["Gentle and kindly.", "Not harmful in effect."], "A benign breeze drifted through the open conservatory doors.")]),
    ("boisterous", "/ˈbɔɪ.stər.əs/", [("adjective", ["Noisy, energetic, and cheerful; rowdy."], "Boisterous laughter spilled from the tavern onto the cobblestones.")]),
    ("brevity", "/ˈbrɛv.ɪ.ti/", [("noun", ["Concise and exact use of words in writing or speech.", "Shortness of time."], "Brevity gives an aphorism its lasting sting.")]),
    ("bucolic", "/bjuːˈkɒl.ɪk/", [("adjective", ["Relating to the pleasant aspects of the countryside and country life."], "Pastoral poems celebrate bucolic afternoons beside stone walls.")]),
    ("callous", "/ˈkæl.əs/", [("adjective", ["Showing or having an insensitive and cruel disregard for others."], "A callous dismissal left the petitioners stunned.")]),
    ("candid", "/ˈkæn.dɪd/", [("adjective", ["Truthful and straightforward; frank."], "Thank you for a candid critique of the rough draft.")]),
    ("capitulate", "/kəˈpɪtʃ.ʊ.leɪt/", [("verb", ["To cease to resist an opponent or an unwelcome demand; surrender."], "Outnumbered and out of rations, the garrison chose to capitulate.")]),
    ("catharsis", "/kəˈθɑːr.sɪs/", [("noun", ["The process of releasing, and thereby providing relief from, strong or repressed emotions."], "Tragedy offers the audience a quiet emotional catharsis.")]),
    ("censure", "/ˈsɛn.ʃər/", [("noun", ["Strong disapproval or harsh criticism."], "The senator faced formal censure from her colleagues."), ("verb", ["To express severe disapproval of someone or something, typically in a formal statement."], "Critics were quick to censure the careless restoration.")]),
    ("clairvoyant", "/klɛərˈvɔɪ.ənt/", [("adjective", ["Having or claiming to have an uncanny insight into future events."], "Her warnings about the market crash seemed almost clairvoyant.")]),
    ("clandestine", "/klænˈdɛs.tɪn/", [("adjective", ["Kept secret or done secretively, especially because illicit."], "Clandestine printing presses operated in cellar workshops.")]),
    ("clemency", "/ˈklɛm.ən.si/", [("noun", ["Mercy; lenience."], "Petitioners appealed to the governor for clemency.")]),
    ("coalesce", "/ˌkoʊ.əˈlɛs/", [("verb", ["To come together to form one mass or whole."], "Scattered ideas began to coalesce into a unified chapter.")]),
    ("concise", "/kənˈsaɪs/", [("adjective", ["Giving a lot of information clearly and in a few words; brief but comprehensive."], "Flashcards work best with concise, memorable definitions.")]),
    ("congenial", "/kənˈdʒiː.ni.əl/", [("adjective", ["Pleasant because of a personality, qualities, or interests that are similar to one's own."], "The reading room offered a congenial refuge on rainy afternoons.")]),
    ("conjecture", "/kənˈdʒɛk.tʃər/", [("noun", ["An opinion or conclusion formed on the basis of incomplete information."], "Without dated letters, the biographer refused to indulge in conjecture.")]),
    ("conspicuous", "/kənˈspɪk.ju.əs/", [("adjective", ["Standing out so as to be clearly visible; attracting notice."], "A scarlet coat was conspicuous against the monochrome fog.")]),
    ("convivial", "/kənˈvɪv.i.əl/", [("adjective", ["Friendly, lively, and enjoyable."], "A convivial supper followed the opening-night performance.")]),
    ("copious", "/ˈkoʊ.pi.əs/", [("adjective", ["Abundant in supply or quantity."], "She filled margins with copious pencil annotations.")]),
    ("cryptic", "/ˈkrɪp.tɪk/", [("adjective", ["Having a meaning that is mysterious or obscure."], "A cryptic postscript hinted at a hidden compartment in the desk.")]),
    ("cursory", "/ˈkɜːr.sər.i/", [("adjective", ["Hasty and therefore not thorough or detailed."], "Even a cursory glance revealed three typographical errors.")]),
    ("dauntless", "/ˈdɔːnt.ləs/", [("adjective", ["Showing fearlessness and determination."], "Dauntless explorers charted the ice shelf by sextant.")]),
    ("debilitate", "/dɪˈbɪl.ɪ.teɪt/", [("verb", ["To make someone weak and infirm; hinder or weaken."], "Prolonged fever can debilitate even seasoned travelers.")]),
    ("decorum", "/dɪˈkɔː.rəm/", [("noun", ["Behavior in keeping with good taste and propriety."], "Parliamentary debate demanded outward decorum despite fierce disagreement.")]),
    ("demure", "/dɪˈmjʊər/", [("adjective", ["Reserved, modest, and shy."], "Behind a demure glance lay sharp comedic timing.")]),
    ("deride", "/dɪˈraɪd/", [("verb", ["To express contempt for; ridicule."], "Short-sighted reviewers often deride works ahead of their era.")]),
    ("desolate", "/ˈdɛs.ə.lɪt/", [("adjective", ["Deserted of people and in a state of bleak and dismal emptiness.", "Feeling utter wretchedness."], "Wind swept across the desolate moorland before dawn.")]),
    ("deterrent", "/dɪˈtɜːr.ənt/", [("noun", ["A thing that discourages or is intended to discourage someone from doing something."], "Clear lightning rods served as a reliable deterrent against roof fires.")]),
    ("devious", "/ˈdiː.vi.əs/", [("adjective", ["Showing a skillful use of underhanded tactics to achieve goals."], "The villain devised a devious scheme to forge the will.")]),
    ("diffident", "/ˈdɪf.ɪ.dənt/", [("adjective", ["Modest or shy because of a lack of self-confidence."], "A diffident student spoke softly yet offered the sharpest insight.")]),
    ("digress", "/daɪˈɡrɛs/", [("verb", ["To leave the main subject temporarily in speech or writing."], "Forgive me if I digress briefly into nineteenth-century typography.")]),
    ("discerning", "/dɪˈsɜːr.nɪŋ/", [("adjective", ["Having or showing good judgment."], "A discerning reader spots unearned sentimentality immediately.")]),
    ("discourse", "/ˈdɪs.kɔːrs/", [("noun", ["Written or spoken communication or debate."], "Civic discourse thrives when participants listen carefully.")]),
    ("disillusion", "/ˌdɪs.ɪˈluː.ʒən/", [("verb", ["To cause someone to realize that a belief or ideal is false."], "Realities of war swiftly disillusioned the young recruits.")]),
    ("dogmatic", "/dɒɡˈmæt.ɪk/", [("adjective", ["Inclined to lay down principles as incontrovertibly true."], "Good science remains curious rather than dogmatic.")]),
    ("dubious", "/ˈdjuː.bi.əs/", [("adjective", ["Hesitating or doubting.", "Not to be relied upon; suspect."], "Historians remain dubious about the unverified diary entry.")]),
    ("eccentric", "/ɪkˈsɛn.trɪk/", [("adjective", ["Unconventional and slightly strange."], "An eccentric inventor lined his hallway with brass pendulums.")]),
    ("efficacy", "/ˈɛf.ɪ.kə.si/", [("noun", ["The ability to produce a desired or intended result."], "Field trials confirmed the efficacy of the new filtration membrane.")]),
    ("egregious", "/ɪˈɡriː.dʒəs/", [("adjective", ["Outstandingly bad; shocking."], "Leaving out the bibliography was an egregious oversight.")]),
    ("elusive", "/ɪˈluː.sɪv/", [("adjective", ["Difficult to find, catch, or achieve."], "The exact tone of the poem proved elusive in translation.")]),
    ("embolden", "/ɪmˈboʊl.dən/", [("verb", ["To give someone the courage or confidence to do something or to behave in a certain way."], "Early encouragement can embolden hesitant writers.")]),
    ("enigmatic", "/ˌɛn.ɪɡˈmæt.ɪk/", [("adjective", ["Difficult to interpret or understand; mysterious."], "An enigmatic smile lingers at the edge of Vermeer's canvas.")]),
    ("erudite", "/ˈɛr.ʊ.daɪt/", [("adjective", ["Having or showing great knowledge or learning."], "Her erudite footnotes traced the phrase back to Cicero.")]),
    ("evanescent", "/ˌɛv.əˈnɛs.ənt/", [("adjective", ["Soon passing out of sight, memory, or existence; quickly fading."], "Morning mist over the Thames was evanescent as breath on glass.")]),
    ("exculpate", "/ˈɛk.skʌl.peɪt/", [("verb", ["To show or declare that someone is not guilty of wrongdoing."], "Timestamped telegraph logs helped exculpate the stationmaster.")]),
    ("expedient", "/ɪkˈspiː.di.ənt/", [("adjective", ["Convenient and practical although possibly improper or immoral."], "Politicians chose an expedient delay rather than a lasting reform.")]),
    ("extol", "/ɪkˈstoʊl/", [("verb", ["To praise enthusiastically."], "Travelers never tire of extolling the library's sunlit dome.")]),
    ("facetious", "/fəˈsiː.ʃəs/", [("adjective", ["Treating serious issues with deliberately inappropriate humor; flippant."], "His facetious remark broke the tension only for a moment.")]),
    ("fallacious", "/fəˈleɪ.ʃəs/", [("adjective", ["Based on a mistaken belief; logically unsound."], "Appealing solely to tradition is a fallacious substitute for evidence.")]),
    ("fervent", "/ˈfɜːr.vənt/", [("adjective", ["Having or displaying a passionate intensity."], "A fervent letter pleaded for the preservation of the old theater.")]),
    ("fickle", "/ˈfɪk.əl/", [("adjective", ["Changing frequently, especially as regards one's loyalties, interests, or affection."], "Literary fame can be fickle from one decade to the next.")]),
    ("fortitude", "/ˈfɔːr.tɪ.tjuːd/", [("noun", ["Courage in pain or adversity."], "She endured the winter crossing with quiet fortitude.")]),
    ("furtive", "/ˈfɜːr.tɪv/", [("adjective", ["Attempting to avoid notice or attention, typically because of guilt; secretive."], "A furtive glance toward the staircase gave away his hurry.")]),
    ("garrulous", "/ˈɡær.ə.ləs/", [("adjective", ["Excessively talkative, especially on trivial matters."], "A garrulous coachman narrated the gossip of every parish.")]),
    ("gregarious", "/ɡrɪˈɡɛər.i.əs/", [("adjective", ["Fond of company; sociable."], "Gregarious café regulars debated poetry until closing time.")]),
    ("harbinger", "/ˈhɑːr.bɪn.dʒər/", [("noun", ["A person or thing that announces or signals the approach of another."], "Swallows wheeling above the eaves are a welcome harbinger of spring.")]),
    ("haughty", "/ˈhɔː.ti/", [("adjective", ["Arrogantly superior and disdainful."], "A haughty butler examined the muddy boots in silence.")]),
    ("idiosyncratic", "/ˌɪd.i.oʊ.sɪŋˈkræt.ɪk/", [("adjective", ["Peculiar to an individual; distinctive and quirky."], "Dickens's idiosyncratic punctuation mimics spoken cadence.")]),
    ("immutable", "/ɪˈmjuː.tə.bəl/", [("adjective", ["Unchanging over time or unable to be changed."], "Mathematical truths feel immutable amid shifting fashions.")]),
    ("impartial", "/ɪmˈpɑːr.ʃəl/", [("adjective", ["Treating all rivals or disputants equally; fair and just."], "An impartial referee earns respect from both benches.")]),
    ("impervious", "/ɪmˈpɜːr.vi.əs/", [("adjective", ["Not allowing fluid to pass through.", "Unable to be affected by."], "He seemed impervious to both flattery and ridicule.")]),
    ("impetuous", "/ɪmˈpɛtʃ.u.əs/", [("adjective", ["Acting or done quickly and without thought or care."], "An impetuous wager cost him the entire estate.")]),
    ("implausible", "/ɪmˈplɔː.zɪ.bəl/", [("adjective", ["Not seeming reasonable or probable; failing to convince."], "Coincidences piled up until the alibi sounded implausible.")]),
    ("incessant", "/ɪnˈsɛs.ənt/", [("adjective", ["Continuing without pause or interruption."], "Incessant rain drummed against the slate roof all November.")]),
    ("incisive", "/ɪnˈsaɪ.sɪv/", [("adjective", ["Intelligently analytical and clear-thinking."], "Her incisive review cut straight to the novel's structural flaw.")]),
    ("indifferent", "/ɪnˈdɪf.ər.ənt/", [("adjective", ["Having no particular interest or sympathy; unconcerned.", "Neither good nor bad; mediocre."], "The sea remains indifferent to the grandest ships.")]),
    ("indolent", "/ˈɪn.də.lənt/", [("adjective", ["Wanting to avoid activity or exertion; lazy."], "An indolent afternoon slipped by in the hammock.")]),
    ("ineffable", "/ɪnˈɛf.ə.bəl/", [("adjective", ["Too great or extreme to be expressed or described in words."], "An ineffable stillness settles over a snow-blanketed pine forest.")]),
    ("innocuous", "/ɪˈnɒk.ju.əs/", [("adjective", ["Not harmful or offensive."], "What looked like an innocuous clause concealed a steep penalty.")]),
    ("insidious", "/ɪnˈsɪd.i.əs/", [("adjective", ["Proceeding in a gradual, subtle way, but with harmful effects."], "Rust is an insidious enemy of neglected ironwork.")]),
    ("intrepid", "/ɪnˈtrɛp.ɪd/", [("adjective", ["Fearless; adventurous."], "Intrepid botanists cataloged alpine flora above the timberline.")]),
    ("inundate", "/ˈɪn.ʌn.deɪt/", [("verb", ["To overwhelm someone with things or people to be dealt with.", "To flood."], "Requests threatened to inundate the small archival desk.")]),
    ("irascible", "/ɪˈræs.ə.bəl/", [("adjective", ["Having or showing a tendency to be easily angered."], "Beneath an irascible exterior, the old captain hid steady loyalty.")]),
    ("jocular", "/ˈdʒɒk.jʊ.lər/", [("adjective", ["Fond of or characterized by joking; humorous or playful."], "A jocular toast put the nervous newcomers at ease.")]),
    ("labyrinthine", "/ˌlæb.əˈrɪn.θaɪn/", [("adjective", ["Like a labyrinth; irregular, twisting, and complicated."], "London's labyrinthine courts baffled country visitors.")]),
    ("laudable", "/ˈlɔː.də.bəl/", [("adjective", ["Deserving praise and commendation."], "Preserving public-domain texts for free access is a laudable effort.")]),
    ("lethargic", "/ləˈθɑːr.dʒɪk/", [("adjective", ["Affected by lethargy; sluggish and apathetic."], "Heavy humidity left the whole street feeling lethargic.")]),
    ("lucid", "/ˈluː.sɪd/", [("adjective", ["Expressed clearly; easy to understand.", "Bright or luminous."], "Her lucid explanation untangled quantum interference in five minutes.")]),
    ("loquacious", "/loʊˈkweɪ.ʃəs/", [("adjective", ["Tending to talk a great deal; talkative."], "A loquacious fellow passenger recounted every mile of the railway.")]),
    ("malevolent", "/məˈlɛv.ə.lənt/", [("adjective", ["Having or showing a wish to do evil to others."], "Shadows stretched like malevolent figures across the attic floorboards.")]),
    ("malleable", "/ˈmæl.i.ə.bəl/", [("adjective", ["Able to be hammered or pressed permanently out of shape without breaking.", "Easily influenced; pliable."], "Gold is malleable enough to be beaten into paper-thin leaf.")]),
    ("mercurial", "/mɜːrˈkjʊər.i.əl/", [("adjective", ["Subject to sudden or unpredictable changes of mood or mind."], "The actor's mercurial temperament kept rehearsals electric.")]),
    ("mundane", "/mʌnˈdeɪn/", [("adjective", ["Lacking interest or excitement; dull.", "Of this earthly world rather than a heavenly or spiritual one."], "Even mundane errands turn memorable in sharp prose.")]),
    ("nebulous", "/ˈnɛb.jʊ.ləs/", [("adjective", ["In the form of a cloud or haze; hazy.", "Vague or ill-defined."], "Turn a nebulous wish into a concrete study plan.")]),
    ("nefarious", "/nɪˈfɛər.i.əs/", [("adjective", ["Wicked or criminal."], "The detective uncovered a nefarious smuggling ring along the docks.")]),
    ("nostalgia", "/nɒˈstæl.dʒə/", [("noun", ["A sentimental longing or wistful affection for the past."], "Scent of cedar shavings stirred sudden nostalgia for his grandfather's workshop.")]),
    ("obdurate", "/ˈɒb.djʊ.rɪt/", [("adjective", ["Stubbornly refusing to change one's opinion or course of action."], "Obdurate pride kept the two brothers apart for twenty years.")]),
    ("oblivious", "/əˈblɪv.i.əs/", [("adjective", ["Not aware of or not concerned about what is happening around one."], "Absorbed in her sketchbook, she was oblivious to the gathering storm.")]),
    ("obscure", "/əbˈskjʊər/", [("adjective", ["Not discovered or known about; uncertain.", "Not clearly expressed or easily understood."], "Prune obscure footnotes before turning notes into flashcards."), ("verb", ["To keep from being seen; conceal."], "Low clouds began to obscure the lighthouse beam.")]),
    ("ominous", "/ˈɒm.ɪ.nəs/", [("adjective", ["Giving the impression that something bad or unpleasant is going to happen; threatening."], "An ominous hush fell over the marsh before thunder rolled.")]),
    ("opulent", "/ˈɒp.jʊ.lənt/", [("adjective", ["Ostentatiously rich and luxurious or lavish."], "Gilded mirrors reflected the opulent ballroom.")]),
    ("palpable", "/ˈpæl.pə.bəl/", [("adjective", ["So intense as to seem almost tangible.", "Able to be touched or felt."], "Anticipation in the concert hall was palpable.")]),
    ("panacea", "/ˌpæn.əˈsiː.ə/", [("noun", ["A solution or remedy for all difficulties or diseases."], "No single study method is a panacea without steady practice.")]),
    ("pedantic", "/pɪˈdæn.tɪk/", [("adjective", ["Excessively concerned with minor details and rules or with displaying academic learning."], "A pedantic footnote interrupted the story's natural flow.")]),
    ("pensive", "/ˈpɛn.sɪv/", [("adjective", ["Engaged in, involving, or reflecting deep or serious thought."], "She stood in pensive silence beside the rain-streaked window.")]),
    ("perceptive", "/pərˈsɛp.tɪv/", [("adjective", ["Having or showing sensitive insight."], "Austen remains one of literature's most perceptive social observers.")]),
    ("perilous", "/ˈpɛr.ə.ləs/", [("adjective", ["Full of danger or risk."], "Winter gales made rounding the cape a perilous passage.")]),
    ("pervasive", "/pərˈveɪ.sɪv/", [("adjective", ["Spreading widely throughout an area or a group of people."], "A pervasive scent of coal smoke hung over nineteenth-century London.")]),
    ("placid", "/ˈplæs.ɪd/", [("adjective", ["Not easily upset or excited; calm and peaceful."], "Oars dipped cleanly into the placid morning lake.")]),
    ("plausible", "/ˈplɔː.zɪ.bəl/", [("adjective", ["Seeming reasonable or probable."], "Her theory offered the most plausible timeline for the eclipse.")]),
    ("poignant", "/ˈpɔɪn.jənt/", [("adjective", ["Evoking a keen sense of sadness or regret."], "The final chapter ends on a poignant note of farewell.")]),
    ("precarious", "/prɪˈkɛər.i.əs/", [("adjective", ["Not securely held or in position; dangerously likely to fall or collapse.", "Dependent on chance; uncertain."], "Books balanced in a precarious tower beside his reading chair.")]),
    ("precocious", "/prɪˈkoʊ.ʃəs/", [("adjective", ["Having developed certain abilities or proclivities at an earlier age than usual."], "The precocious violinist mastered the concerto at eleven.")]),
    ("profound", "/prəˈfaʊnd/", [("adjective", ["Very great or intense.", "Showing great knowledge or insight."], "A single well-timed question sparked a profound shift in perspective.")]),
    ("prolific", "/prəˈlɪf.ɪk/", [("adjective", ["Present in large numbers or quantities; plentiful.", "Producing many works."], "Dickens was a remarkably prolific novelist and journalist.")]),
    ("propitious", "/prəˈpɪʃ.əs/", [("adjective", ["Giving or indicating a good chance of success; favorable."], "Steady trade winds provided propitious conditions for the voyage.")]),
    ("quixotic", "/kwɪkˈsɒt.ɪk/", [("adjective", ["Exceedingly idealistic; unrealistic and impractical."], "Friends smiled at his quixotic plan to print every poem by hand.")]),
    ("rancor", "/ˈræŋ.kər/", [("noun", ["Bitterness or resentfulness, especially when long-standing."], "Years of rivalry faded without lingering rancor.")]),
    ("rebuke", "/rɪˈbjuːk/", [("verb", ["To express sharp disapproval or criticism because of someone's behavior or actions."], "The judge paused to rebuke the unruly gallery."), ("noun", ["An expression of sharp disapproval or criticism."], "A quiet rebuke carried more weight than a tirade.")]),
    ("reclusive", "/rɪˈkluː.sɪv/", [("adjective", ["Avoiding the company of other people; solitary."], "The reclusive poet mailed manuscripts from a quiet New England farmhouse.")]),
    ("redundant", "/rɪˈdʌn.dənt/", [("adjective", ["Not or no longer needed or useful; superfluous."], "Trimming redundant adjectives sharpened every paragraph.")]),
    ("reverie", "/ˈrɛv.ər.i/", [("noun", ["A state of being pleasantly lost in one's thoughts; a daydream."], "A chime from the clock tower broke her afternoon reverie.")]),
    ("rhetoric", "/ˈrɛt.ər.ɪk/", [("noun", ["The art of effective or persuasive speaking or writing."], "Classical rhetoric balances logic, credibility, and emotion.")]),
    ("salient", "/ˈseɪ.li.ənt/", [("adjective", ["Most noticeable or important."], "Underline the three salient findings before closing the brief.")]),
    ("serendipity", "/ˌsɛr.ənˈdɪp.ɪ.ti/", [("noun", ["The occurrence and development of events by chance in a happy or beneficial way."], "Browsing library shelves often rewards readers with pure serendipity.")]),
    ("skeptical", "/ˈskɛp.tɪ.kəl/", [("adjective", ["Not easily convinced; having doubts or reservations."], "Good editors remain skeptical until every citation is verified.")]),
    ("somber", "/ˈsɒm.bər/", [("adjective", ["Dark or dull in color or tone; gloomy.", "Oppressively solemn or sober in mood."], "Charcoal clouds cast a somber light across the harbor.")]),
    ("spurious", "/ˈspjʊər.i.əs/", [("adjective", ["Not being what it purports to be; false or fake."], "Archivists flagged the signature as spurious after testing the ink.")]),
    ("stoic", "/ˈstoʊ.ɪk/", [("adjective", ["Enduring pain and hardship without showing one's feelings or complaining."], "With stoic calm, the watchman waited out the gale.")]),
    ("stringent", "/ˈstrɪn.dʒənt/", [("adjective", ["Strict, precise, and exacting."], "Airworthy seals must pass stringent pressure inspections.")]),
    ("succinct", "/səkˈsɪŋkt/", [("adjective", ["Briefly and clearly expressed."], "Aim for succinct definitions that fit comfortably on a flashcard.")]),
    ("sycophant", "/ˈsɪk.ə.fænt/", [("noun", ["A person who acts obsequiously toward someone important in order to gain advantage."], "A wise ruler distrusts any sycophant who agrees with every whim.")]),
    ("tangible", "/ˈtæn.dʒə.bəl/", [("adjective", ["Perceptible by touch.", "Clear and definite; real."], "Printed flashcards give abstract vocabulary a tangible rhythm.")]),
    ("tedious", "/ˈtiː.di.əs/", [("adjective", ["Too long, slow, or dull; tiresome or monotonous."], "Automation removes the tedious parts of formatting study decks.")]),
    ("transient", "/ˈtræn.zi.ənt/", [("adjective", ["Lasting only for a short time; impermanent."], "Autumn colors are brilliant precisely because they are transient.")]),
    ("trepidation", "/ˌtrɛp.ɪˈdeɪ.ʃən/", [("noun", ["A feeling of fear or agitation about something that may happen."], "He opened the sealed examination envelope with slight trepidation.")]),
    ("turbulent", "/ˈtɜːr.bjʊ.lənt/", [("adjective", ["Characterized by conflict, disorder, or confusion; not controlled or calm."], "Rapid currents turned the narrow strait into turbulent water.")]),
    ("unanimous", "/juːˈnæn.ɪ.məs/", [("adjective", ["Fully in agreement."], "The jury returned a unanimous recommendation for restoration.")]),
    ("unwarranted", "/ʌnˈwɒr.ən.tɪd/", [("adjective", ["Not justified or authorized."], "Unwarranted assumptions often obscure straightforward evidence.")]),
    ("vacillate", "/ˈvæs.ɪ.leɪt/", [("verb", ["To alternate or waver between different opinions or actions; be indecisive."], "Critics continued to vacillate between calling the work bold or reckless.")]),
    ("vehement", "/ˈviː.ə.mənt/", [("adjective", ["Showing strong feeling; forceful, passionate, or intense."], "A vehement objection echoed from the back row.")]),
    ("veracity", "/vəˈræs.ɪ.ti/", [("noun", ["Conformity to facts; accuracy and truthfulness."], "Witness notebooks confirmed the veracity of the captain's log.")]),
    ("verbose", "/vɜːrˈboʊs/", [("adjective", ["Using or expressed in more words than are needed."], "Replace verbose clauses with active, concrete verbs.")]),
    ("vicarious", "/vaɪˈkɛər.i.əs/", [("adjective", ["Experienced in the imagination through the feelings or actions of another person."], "Readers take vicarious delight in sea voyages from a warm armchair.")]),
    ("vigilant", "/ˈvɪdʒ.ɪ.lənt/", [("adjective", ["Keeping careful watch for possible danger or difficulties."], "Lookouts stayed vigilant along the foggy coast.")]),
    ("zealous", "/ˈzɛl.əs/", [("adjective", ["Having or showing zeal; fervently devoted."], "Zealous volunteers cataloged ten thousand pamphlets over one summer.")]),
]


def to_compact_entry(word: str, ipa: str, senses: list[RawSense]) -> dict[str, Any]:
    return {
        "w": word,
        "ipa": ipa,
        "s": [
            {
                "p": pos,
                "d": defs,
                "e": example,
            }
            for pos, defs, example in senses
        ],
    }


def to_pack_entry(word: str, ipa: str, senses: list[RawSense], tags: list[str]) -> dict[str, Any]:
    return {
        "word": word,
        "ipa": ipa,
        "senses": [
            {
                "partOfSpeech": pos,
                "definitions": defs,
                "example": example,
            }
            for pos, defs, example in senses
        ],
        "tags": tags,
    }


def parse_wiktionary_jsonl(jsonl_path: Path, limit: int = 50000) -> dict[str, dict[str, Any]]:
    """Optional streaming importer for Kaikki / Wiktextract English JSONL dumps."""
    imported: dict[str, dict[str, Any]] = {}
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if len(imported) >= limit:
                break
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("lang_code") != "en":
                continue
            word = str(obj.get("word", "")).strip()
            if not word or " " in word or not word.isalpha():
                continue
            key = word.lower()
            ipa = ""
            for sound in obj.get("sounds", []) or []:
                if isinstance(sound, dict) and sound.get("ipa"):
                    ipa = str(sound["ipa"]).strip()
                    break
            pos = str(obj.get("pos", "noun")).strip() or "noun"
            defs: list[str] = []
            example = ""
            for sense in obj.get("senses", []) or []:
                if not isinstance(sense, dict):
                    continue
                for g in sense.get("glosses", []) or []:
                    g_str = str(g).strip()
                    if g_str and g_str not in defs:
                        defs.append(g_str)
                        break
                if not example:
                    for ex in sense.get("examples", []) or []:
                        if isinstance(ex, dict) and ex.get("text"):
                            example = str(ex["text"]).strip()
                            break
                if len(defs) >= 3:
                    break
            if not defs:
                continue
            existing = imported.get(key)
            sense_obj = {"p": pos, "d": defs[:3], "e": example}
            if existing:
                if not existing["ipa"] and ipa:
                    existing["ipa"] = ipa
                if len(existing["s"]) < 4:
                    existing["s"].append(sense_obj)
            else:
                imported[key] = {"w": word, "ipa": ipa, "s": [sense_obj]}
    return imported


def build_all(
    out_dir: Path,
    pretty: bool = False,
    extra_path: Path | None = None,
    wiktionary_jsonl: Path | None = None,
) -> None:
    packs_dir = out_dir / "packs"
    packs_dir.mkdir(parents=True, exist_ok=True)

    dump_kwargs: dict[str, Any] = (
        {"indent": 2, "ensure_ascii": False}
        if pretty
        else {"separators": (",", ":"), "ensure_ascii": False}
    )

    entries_map: dict[str, dict[str, Any]] = {}

    # 1. Optional bulk Wiktionary JSONL base (curated entries below override/refine)
    if wiktionary_jsonl is not None:
        entries_map.update(parse_wiktionary_jsonl(wiktionary_jsonl))

    # 2. Additional curated entries
    for word, ipa, senses in EXTRA_LOCAL_ENTRIES:
        entries_map[word.lower()] = to_compact_entry(word, ipa, senses)

    # 3. Starter packs (also indexed in local-dict.json for 100% offline hit rate)
    pack_index: list[dict[str, Any]] = []
    for pack in PACK_DEFINITIONS:
        pack_entries = []
        for word, ipa, senses in pack["entries"]:
            entries_map[word.lower()] = to_compact_entry(word, ipa, senses)
            pack_entries.append(to_pack_entry(word, ipa, senses, pack["tags"]))

        pack_payload = {
            "id": pack["id"],
            "title": pack["title"],
            "category": pack["category"],
            "subtitle": pack["subtitle"],
            "description": pack["description"],
            "deckName": pack["deckName"],
            "accent": pack["accent"],
            "entries": pack_entries,
        }
        pack_file = packs_dir / f"{pack['id']}.json"
        pack_file.write_text(json.dumps(pack_payload, **dump_kwargs), encoding="utf-8")

        pack_index.append(
            {
                "id": pack["id"],
                "title": pack["title"],
                "category": pack["category"],
                "subtitle": pack["subtitle"],
                "description": pack["description"],
                "deckName": pack["deckName"],
                "accent": pack["accent"],
                "wordCount": len(pack_entries),
                "sampleWords": [e["word"] for e in pack_entries[:5]],
                "file": f"{pack['id']}.json",
            }
        )

    # 4. Optional custom extra JSON merge
    if extra_path is not None:
        raw_extra = json.loads(extra_path.read_text(encoding="utf-8"))
        extra_entries = raw_extra.get("entries", raw_extra)
        if isinstance(extra_entries, dict):
            for k, v in extra_entries.items():
                entries_map[k.lower()] = v

    sorted_entries = dict(sorted(entries_map.items(), key=lambda kv: kv[0]))
    dict_payload = {
        "meta": {
            "version": "1.0.0",
            "schema": "compact-v1",
            "count": len(sorted_entries),
        },
        "entries": sorted_entries,
    }

    dict_json = json.dumps(dict_payload, sort_keys=True, **dump_kwargs)
    dict_bytes = dict_json.encode("utf-8")
    dict_path = out_dir / "local-dict.json"
    dict_path.write_bytes(dict_bytes)

    index_path = packs_dir / "index.json"
    index_path.write_text(json.dumps(pack_index, **dump_kwargs), encoding="utf-8")

    gz_bytes = gzip.compress(dict_bytes, compresslevel=9)
    print(f"Built {dict_path}: {len(sorted_entries)} entries")
    print(f"  Raw size:  {len(dict_bytes):,} bytes ({len(dict_bytes) / 1024:.1f} KiB)")
    print(f"  Gzip size: {len(gz_bytes):,} bytes ({len(gz_bytes) / 1024:.1f} KiB)")
    print(f"Built {len(pack_index)} starter packs in {packs_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Vocab-to-Anki local dictionary and starter packs.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory (default: public/data)")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON instead of minified output")
    parser.add_argument("--extra", type=Path, default=None, help="Optional extra JSON entries file to merge")
    parser.add_argument("--wiktionary-jsonl", type=Path, default=None, help="Optional Kaikki/Wiktionary JSONL dump")
    args = parser.parse_args()

    build_all(
        out_dir=args.out_dir,
        pretty=args.pretty,
        extra_path=args.extra,
        wiktionary_jsonl=args.wiktionary_jsonl,
    )


if __name__ == "__main__":
    main()
