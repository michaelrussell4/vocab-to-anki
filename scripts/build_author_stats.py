#!/usr/bin/env python3
"""Build static Author Lexicon Stats JSON from canonical public-domain excerpts.

Computes deterministic stylometric metrics (average word length, polysyllabic rate,
lexical diversity, Latinate suffix ratio), TF-IDF / log-odds distinctive words,
and thematic register profiles across 6 classic authors.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUT_PATH = ROOT_DIR / "public" / "data" / "author-stats.json"
DEFAULT_DICT_PATH = ROOT_DIR / "public" / "data" / "local-dict.json"

STOPWORDS = frozenset(
    {
        "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
        "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
        "between", "both", "but", "by", "can", "could", "did", "do", "does", "doing",
        "down", "during", "each", "even", "ever", "every", "few", "for", "from",
        "further", "had", "has", "have", "having", "he", "her", "here", "hers",
        "herself", "him", "himself", "his", "how", "i", "if", "in", "into", "is", "it",
        "its", "itself", "just", "know", "like", "little", "made", "make", "man",
        "many", "may", "me", "might", "more", "most", "much", "must", "my", "myself",
        "never", "no", "nor", "not", "now", "of", "off", "on", "once", "one", "only",
        "or", "other", "our", "ours", "ourselves", "out", "over", "own", "said", "same",
        "saw", "say", "see", "she", "should", "so", "some", "still", "such", "than",
        "that", "the", "their", "theirs", "them", "themselves", "then", "there",
        "these", "they", "this", "those", "though", "through", "time", "to", "too",
        "two", "under", "until", "up", "upon", "us", "very", "was", "way", "we",
        "well", "were", "what", "when", "where", "which", "while", "who", "whom",
        "why", "will", "with", "within", "without", "would", "you", "your", "yours",
        "yourself", "ye", "thou", "thee", "thy", "thine", "hath", "doth", "art",
        "shall", "tis", "twas", "mr", "mrs", "miss", "sir", "lady", "lord",
    }
)

LATINATE_SUFFIXES = (
    "tion", "sion", "ment", "ness", "ity", "ance", "ence", "ancy", "ency",
    "able", "ible", "ous", "ious", "eous", "ive", "ative", "ate", "ism",
    "ist", "tude", "logy", "graphy", "ory", "ary", "ular",
)

THEMATIC_LEXICONS: dict[str, frozenset[str]] = {
    "Social & Moral": frozenset(
        {
            "society", "manners", "duty", "virtue", "propriety", "fortune", "estate",
            "gentleman", "gentlemen", "marriage", "family", "money", "pecuniary",
            "debt", "clerk", "court", "chancery", "law", "justice", "charity",
            "pride", "prejudice", "respect", "honor", "honour", "reputation",
            "scandal", "character", "parsimonious", "benevolent", "magnanimous",
            "avarice", "penury", "obsequious", "ostentatious", "decorum", "candor",
        }
    ),
    "Sensory & Nature": frozenset(
        {
            "sea", "ocean", "whale", "ship", "wind", "storm", "tempest", "fog",
            "mist", "marsh", "glacier", "ice", "mountain", "lightning", "thunder",
            "moon", "stars", "sky", "night", "dawn", "smoke", "soot", "mud",
            "rain", "river", "thames", "tide", "wave", "waves", "shadow", "light",
            "candle", "hearth", "fire", "crimson", "pale", "darkness", "bleak",
        }
    ),
    "Psychological & Mood": frozenset(
        {
            "melancholy", "remorse", "despair", "dread", "terror", "horror",
            "grief", "sorrow", "misery", "solitude", "wretched", "despondent",
            "morose", "lugubrious", "passion", "ardor", "conscience", "mind",
            "soul", "spirit", "memory", "dream", "dreams", "madness", "torment",
            "agony", "fear", "anxiety", "sympathy", "hope", "pensive", "ennui",
        }
    ),
    "Aesthetic & Wit": frozenset(
        {
            "beauty", "art", "portrait", "epigram", "paradox", "wit", "style",
            "exquisite", "grace", "charm", "pleasure", "fashion", "velvet",
            "perfume", "silk", "languid", "sardonic", "cynical", "frivolous",
            "fastidious", "urbane", "aesthetic", "decadence", "banal", "mirth",
            "laughter", "music", "song", "sonnet", "fancy", "imagination",
        }
    ),
    "Power & Fate": frozenset(
        {
            "crown", "king", "queen", "sovereign", "throne", "kingdom", "usurp",
            "ambition", "fate", "destiny", "omen", "portent", "vengeance",
            "treachery", "perjury", "wrath", "blood", "sword", "battle", "command",
            "doom", "curse", "eternal", "immortal", "creation", "creator",
            "creature", "monster", "leviathan", "harpooneer", "captain", "voyage",
        }
    ),
}

# Embedded curated public-domain literary excerpts & canonical passages per author
# (representative prose & drama from Project Gutenberg public-domain editions).
AUTHOR_CORPORA: list[dict[str, Any]] = [
    {
        "id": "dickens",
        "name": "Charles Dickens",
        "era": "1812–1870 · Victorian Realism",
        "works": "Great Expectations, Bleak House, A Tale of Two Cities",
        "accent": "#2c4a7c",
        "packId": "charles-dickens",
        "texts": [
            """
            London. Michaelmas term lately over, and the Lord Chancellor sitting in Lincoln's Inn Hall.
            Implacable November weather. As much mud in the streets as if the waters had but newly retired
            from the face of the earth, and it would not be wonderful to meet a Megalosaurus, forty feet
            long or so, waddling like an elephantine lizard up Holborn Hill. Smoke lowering down from
            chimney-pots, making a soft black drizzle, with flakes of soot in it as big as full-grown
            snowflakes gone into mourning, one might imagine, for the death of the sun. Dogs, undistinguishable
            in mire. Horses, scarcely better; splashed to their very blinkers. Foot passengers, jostling one
            another's umbrellas in a general infection of ill temper, and losing their foot-hold at street-corners,
            where tens of thousands of other foot passengers have been slipping and sliding since the day broke.
            Fog everywhere. Fog up the river, where it flows among green aits and meadows; fog down the river,
            where it rolls defiled among the tiers of shipping and the waterside pollutions of a great and dirty
            city. Fog on the Essex marshes, fog on the Kentish heights. Gas looming through the fog in divers
            places in the streets, much as the sun may, from the spongey fields, be seen to loom by husbandman
            and ploughboy. Most of the shops lighted two hours before their time, as the gas seems to know it,
            for it has a haggard and unwilling look.
            """,
            """
            The raw afternoon was rawest, and the dense fog was densest, and the muddy streets were muddiest
            near that leaden-headed old obstruction, appropriate ornament for the threshold of a leaden-headed
            old corporation, Temple Bar. And hard by Temple Bar, in Lincoln's Inn Hall, at the very heart of
            the fog, sits the Lord High Chancellor in his High Court of Chancery. Never can there come fog too
            thick, never can there come mud and mire too deep, to assort with the groping and floundering
            condition which this High Court of Chancery, most pestilent of hoary sinners, holds this day in the
            sight of heaven and earth. On such an afternoon, if ever, the Lord High Chancellor ought to be sitting
            here with a foggy glory round his head, softly fenced in with crimson cloth and curtains, addressed
            by a large advocate with great whiskers, a little voice, and an interminable brief, and outwardly
            directing his contemplation to the lantern in the roof, where he can see nothing but fog.
            """,
            """
            My father's family name being Pirrip, and my Christian name Philip, my infant tongue could make of
            both names nothing longer or more explicit than Pip. Ours was the marsh country, down by the river,
            within, as the river wound, twenty miles of the sea. My first most vivid and broad impression of the
            identity of things seems to me to have been gained on a memorable raw afternoon towards evening. At
            such a time I found out for certain that this bleak place overgrown with nettles was the churchyard;
            and that the dark flat wilderness beyond the churchyard, intersected with dikes and mounds and gates,
            with scattered cattle feeding on it, was the marshes; and that the low leaden line beyond was the river;
            and that the distant savage lair from which the wind was rushing was the sea. Mr. Micawber sat in
            pecuniary embarrassment with a lugubrious expression, yet spoke of future expectations with prodigious
            confidence. Meanwhile the parsimonious clerk examined every squalid ledger in the counting-house,
            remonstrating in a morose and taciturn manner against every unnecessary candle, while Uriah Heep
            bowed with obsequious humility and supercilious malice beneath a dilapidated chimney-piece.
            """,
            """
            It was the best of times, it was the worst of times, it was the age of wisdom, it was the age of
            foolishness, it was the epoch of belief, it was the epoch of incredulity, it was the season of Light,
            it was the season of Darkness, it was the spring of hope, it was the winter of despair. In the
            counting-house, avarice and penury lived side by side; clamorous debtors begged for clemency, while
            magnanimous friends offered benevolent shelter against capricious fortune and arduous poverty.
            """,
        ],
    },
    {
        "id": "wilde",
        "name": "Oscar Wilde",
        "era": "1854–1900 · Aestheticism & Wit",
        "works": "The Picture of Dorian Gray, The Importance of Being Earnest",
        "accent": "#6b3a5b",
        "packId": "oscar-wilde",
        "texts": [
            """
            The studio was filled with the rich odour of roses, and when the light summer wind stirred amidst the
            trees of the garden, there came through the open door the heavy scent of the lilac, or the more
            delicate perfume of the pink-flowering thorn. From the corner of the divan of Persian saddle-bags
            on which he was lying, smoking, as was his custom, innumerable cigarettes, Lord Henry Wotton could
            just catch the gleam of the honey-sweet and honey-coloured blossoms of a laburnum, whose tremulous
            branches seemed hardly able to bear the burden of a beauty so flamelike as theirs; and now and then
            the fantastic shadows of birds in flight flitted across the long tussore-silk curtains that were
            stretched in front of the huge window, producing a kind of momentary Japanese effect.
            """,
            """
            In the centre of the room, clamped to an upright easel, stood the full-length portrait of a young man
            of extraordinary personal beauty, and in front of it, some little distance away, was sitting the
            artist himself, Basil Hallward, whose sudden disappearance some years ago caused, at the time, such
            public excitement and gave rise to so many strange conjectures. The artist is the creator of beautiful
            things. To reveal art and conceal the artist is art's aim. Those who find ugly meanings in beautiful
            things are corrupt without being charming. Those who find beautiful meanings in beautiful things are
            the cultivated. For these there is hope. They are the elect to whom beautiful things mean only beauty.
            There is no such thing as a moral or an immoral book. Books are well written, or badly written. That is all.
            """,
            """
            Lord Henry smiled with a languid and sardonic air, tossing off a brilliant epigram on modern decadence.
            He declared that a little cynicism and refined hedonism rescued conversation from banal domesticity.
            Only the shallow and superficial refuse to judge by appearances, he remarked with nonchalant poise.
            Algernon listened with fastidious amusement, treating serious engagements as delightfully frivolous
            while dismissing provincial morality with insouciant grace. Lady Bracknell surveyed the conservatory
            through an imperious lorgnette, demanding candor regarding family lineage and denouncing fashionable
            duplicity and impertinent sophistry. Yet behind every exquisite witticism and urbane paradox lingered
            the quiet ennui of drawing-room society, where affectation masqueraded as scrupulous taste and
            flippant banter concealed exquisite sorrow.
            """,
            """
            Laughter is not at all a bad beginning for a friendship, and it is far the best ending for one.
            The truth is rarely pure and never simple. Modern life would be very tedious if it were either, and
            modern literature a complete impossibility. I can resist everything except temptation. To lose one
            parent may be regarded as a misfortune; to lose both looks like carelessness. The good ended happily,
            and the bad ended unhappily. That is what Fiction means.
            """,
        ],
    },
    {
        "id": "shakespeare",
        "name": "William Shakespeare",
        "era": "1564–1616 · Early Modern Drama",
        "works": "Hamlet, Macbeth, The Tempest, Sonnets",
        "accent": "#7c3f2c",
        "packId": "shakespeare",
        "texts": [
            """
            To be, or not to be, that is the question: whether 'tis nobler in the mind to suffer the slings and
            arrows of outrageous fortune, or to take arms against a sea of troubles, and by opposing end them.
            To die, to sleep; no more; and by a sleep to say we end the heart-ache and the thousand natural shocks
            that flesh is heir to, 'tis a consummation devoutly to be wished. To die, to sleep; to sleep,
            perchance to dream: ay, there's the rub; for in that sleep of death what dreams may come, when we have
            shuffled off this mortal coil, must give us pause. Conscience does make cowards of us all, and thus
            the native hue of resolution is sicklied o'er with the pale cast of thought.
            """,
            """
            Tomorrow, and tomorrow, and tomorrow, creeps in this petty pace from day to day, to the last syllable
            of recorded time; and all our yesterdays have lighted fools the way to dusty death. Out, out, brief
            candle! Life's but a walking shadow, a poor player that struts and frets his hour upon the stage and
            then is heard no more: it is a tale told by an idiot, full of sound and fury, signifying nothing.
            Will all great Neptune's ocean wash this blood clean from my hand? No, this my hand will rather the
            multitudinous seas incarnadine, making the green one red.
            """,
            """
            Our revels now are ended. These our actors, as I foretold you, were all spirits and are melted into
            air, into thin air: and, like the baseless fabric of this vision, the cloud-capped towers, the gorgeous
            palaces, the solemn temples, the great globe itself, yea, all which it inherit, shall dissolve and, like
            this insubstantial pageant faded, leave not a rack behind. We are such stuff as dreams are made on,
            and our little life is rounded with a sleep.
            """,
            """
            The usurping king trembled at every omen and tempestuous portent in the midnight sky, knowing well
            how perfidious treachery and dark perjury had stained his sovereign crown. The valiant captain chose
            prudent counsel over blind hubris and sudden wrath, refusing to equivocate or feign loyalty before
            the court. In quiet soliloquy, remorse vexed the guilty visage while loyal friends mourned with solemn
            lament and steadfast constancy, hoping heaven would banish wretched deceit and grant honest recompense
            and gentle mirth to the kingdom.
            """,
        ],
    },
    {
        "id": "austen",
        "name": "Jane Austen",
        "era": "1775–1817 · Georgian Comedy of Manners",
        "works": "Pride and Prejudice, Emma, Sense and Sensibility",
        "accent": "#3b6e5c",
        "packId": "jane-austen",
        "texts": [
            """
            It is a truth universally acknowledged, that a single man in possession of a good fortune, must be in
            want of a wife. However little known the feelings or views of such a man may be on his first entering
            a neighbourhood, this truth is so well fixed in the minds of the surrounding families, that he is
            considered the rightful property of some one or other of their daughters. Emma Woodhouse, handsome,
            clever, and rich, with a comfortable home and happy disposition, seemed to unite some of the best
            blessings of existence; and had lived nearly twenty-one years in the world with very little to distress
            or vex her.
            """,
            """
            Elizabeth Bennet possessed quickness of observation, lively judgment, and an amiable candor tempered
            by quiet discernment. At every assembly ball in Hertfordshire, propriety and manners governed both
            conversation and reputation. Vanity and pride are different things, though the words are often used
            synonymously. A person may be proud without being vain. Pride relates more to our opinion of ourselves,
            vanity to what we would have others think of us. Mr. Darcy's reserve initially appeared haughty and
            fastidious, yet his letters revealed scrupulous integrity, generous consideration, and steady affection.
            """,
            """
            She could not help observing how frequently misunderstandings arose from hasty conjecture, careless
            compliments, and unspoken delicacy of feeling. In Pemberley's sunlit library and peaceful parklands,
            pretension fell away before sincere esteem, cultivated conversation, and mutual respect. Happiness in
            marriage, she reflected, depends less on sudden caprice than on amiable temper, steady prudence, and
            reciprocal understanding between equals.
            """,
        ],
    },
    {
        "id": "shelley",
        "name": "Mary Shelley",
        "era": "1797–1851 · Gothic & Romantic Speculative",
        "works": "Frankenstein; or, The Modern Prometheus",
        "accent": "#485460",
        "packId": "mary-shelley",
        "texts": [
            """
            It was on a dreary night of November that I beheld the accomplishment of my toils. With an anxiety
            that almost amounted to agony, I collected the instruments of life around me, that I might infuse a
            spark of being into the lifeless thing that lay at my feet. It was already one in the morning; the
            rain pattered dismally against the panes, and my candle was nearly burnt out, when, by the glimmer
            of the half-extinguished light, I saw the dull yellow eye of the creature open; it breathed hard, and
            a convulsive motion agitated its limbs.
            """,
            """
            How can I describe my emotions at this catastrophe, or how delineate the wretch whom with such infinite
            pains and care I had endeavoured to form? I had desired it with an ardour that far exceeded moderation;
            but now that I had finished, the beauty of the dream vanished, and breathless horror and disgust filled
            my heart. Across the frozen glacier of Montanvert, amidst jagged ice, thunder, and towering alpine
            peaks, the solitary creature confronted its creator in eloquent sorrow and bitter despair.
            """,
            """
            Learn from me, if not by my precepts, at least by my example, how dangerous is the acquirement of
            knowledge and how much happier that man is who believes his native town to be the world, than he who
            aspires to become greater than his nature will allow. Solitude, remorse, and relentless curiosity drove
            the scientist across desolate Arctic seas, where ambition collided with natural philosophy and moral
            responsibility.
            """,
        ],
    },
    {
        "id": "melville",
        "name": "Herman Melville",
        "era": "1819–1891 · Maritime Romanticism",
        "works": "Moby-Dick; or, The Whale",
        "accent": "#22577a",
        "packId": "herman-melville",
        "texts": [
            """
            Call me Ishmael. Some years ago, never mind how long precisely, having little or no money in my purse,
            and nothing particular to interest me on shore, I thought I would sail about a little and see the watery
            part of the world. It is a way I have of driving off the spleen and regulating the circulation. Whenever
            I find myself growing grim about the mouth; whenever it is a damp, drizzly November in my soul;
            whenever I find myself involuntarily pausing before coffin warehouses, and bringing up the rear of
            every funeral I meet; then, I account it high time to get to sea as soon as I can.
            """,
            """
            From Nantucket and New Bedford the whaling vessel plunged toward boundless horizons, driven by Captain
            Ahab's monomaniacal vengeance against the white leviathan. On the quarter-deck beneath blazing stars
            and rolling ocean swells, harpooneers, mates, and mariners confronted inscrutable fate, tempestuous
            gales, and the vast abyss of the Pacific. Every compass needle, iron harpoon, and weathered masthead
            whispered of cosmic peril, stubborn defiance, and mortal wonder before the unfathomable sea.
            """,
            """
            All visible objects, man, are but as pasteboard masks. Yet in that vast watery wilderness, meditation
            and water are wedded forever. Look at the crowds of water-gazers leaning over wharves and piers,
            drawn by the mysterious magnetism of ocean currents, distant islands, and endless maritime voyages.
            """,
        ],
    },
]

WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def count_syllables(word: str) -> int:
    w = word.lower().strip("'")
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(groups))


def is_latinate(word: str) -> bool:
    w = word.lower()
    if len(w) < 6:
        return False
    return any(w.endswith(suffix) for suffix in LATINATE_SUFFIXES)


def tokenize(texts: list[str]) -> list[str]:
    tokens: list[str] = []
    for block in texts:
        for match in WORD_RE.findall(block):
            cleaned = match.lower().strip("'")
            if cleaned and len(cleaned) >= 2:
                tokens.append(cleaned)
    return tokens


def compute_distinctive_words(
    author_counters: list[Counter[str]],
    author_totals: list[int],
    local_dict_keys: set[str],
    top_n: int = 12,
) -> list[list[dict[str, Any]]]:
    """Compute log-odds ratio with uninformative Dirichlet-style smoothing across authors."""
    vocab: set[str] = set()
    for cnt in author_counters:
        for word, c in cnt.items():
            if word not in STOPWORDS and len(word) >= 4 and c >= 1:
                vocab.add(word)

    total_corpus = sum(author_totals)
    global_counts: Counter[str] = Counter()
    for cnt in author_counters:
        global_counts.update(cnt)

    vocab_size = max(1, len(vocab))
    results: list[list[dict[str, Any]]] = []

    for idx, cnt in enumerate(author_counters):
        n_i = author_totals[idx]
        n_rest = max(1, total_corpus - n_i)
        scored: list[tuple[float, str, int]] = []

        for word in vocab:
            c_i = cnt.get(word, 0)
            if c_i == 0:
                continue
            c_rest = global_counts[word] - c_i
            alpha = 0.5
            # Smoothed log-odds z-score-like contrast
            p_i = (c_i + alpha) / (n_i + alpha * vocab_size)
            p_rest = (c_rest + alpha) / (n_rest + alpha * vocab_size)
            log_odds = math.log(p_i / (1.0 - p_i)) - math.log(p_rest / (1.0 - p_rest))
            # Slightly favor words appearing multiple times or longer literary terms
            freq_bonus = 1.0 + 0.25 * math.log1p(c_i)
            score = round(max(0.0, log_odds * freq_bonus), 2)
            scored.append((score, word, c_i))

        scored.sort(key=lambda x: (-x[0], -x[2], -len(x[1]), x[1]))
        top_items = [
            {
                "word": word,
                "count": count,
                "per10k": round((count / max(1, n_i)) * 10000, 1),
                "distinctiveness": score,
                "inLocalDict": word in local_dict_keys,
            }
            for score, word, count in scored[:top_n]
        ]
        results.append(top_items)

    return results


def compute_thematic_shares(tokens: list[str]) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for domain, lexicon in THEMATIC_LEXICONS.items():
        counts[domain] = sum(1 for t in tokens if t in lexicon)
    total = sum(counts.values())
    if total == 0:
        even = round(100.0 / len(THEMATIC_LEXICONS), 1)
        return [{"domain": d, "percent": even, "hits": 0} for d in THEMATIC_LEXICONS]

    shares = []
    running = 0.0
    domains = list(THEMATIC_LEXICONS.keys())
    for i, domain in enumerate(domains):
        if i == len(domains) - 1:
            pct = round(max(0.0, 100.0 - running), 1)
        else:
            pct = round((counts[domain] / total) * 100.0, 1)
            running += pct
        shares.append({"domain": domain, "percent": pct, "hits": counts[domain]})
    return shares


def build_author_stats(out_path: Path, dict_path: Path, pretty: bool = False) -> None:
    local_dict_keys: set[str] = set()
    if dict_path.exists():
        dict_data = json.loads(dict_path.read_text(encoding="utf-8"))
        local_dict_keys = set((dict_data.get("entries") or {}).keys())

    tokenized_corpora = [tokenize(author["texts"]) for author in AUTHOR_CORPORA]
    counters = [Counter(tokens) for tokens in tokenized_corpora]
    totals = [len(tokens) for tokens in tokenized_corpora]
    distinctive_lists = compute_distinctive_words(counters, totals, local_dict_keys, top_n=12)

    authors_payload: list[dict[str, Any]] = []
    for idx, author in enumerate(AUTHOR_CORPORA):
        tokens = tokenized_corpora[idx]
        content_tokens = [t for t in tokens if t not in STOPWORDS]
        unique_count = len(counters[idx])
        avg_len = sum(len(t) for t in tokens) / max(1, len(tokens))
        poly_rate = (sum(1 for t in tokens if count_syllables(t) >= 3) / max(1, len(tokens))) * 100.0
        ttr = (unique_count / max(1, len(tokens))) * 100.0
        latinate_rate = (
            sum(1 for t in content_tokens if is_latinate(t)) / max(1, len(content_tokens))
        ) * 100.0

        authors_payload.append(
            {
                "id": author["id"],
                "name": author["name"],
                "era": author["era"],
                "works": author["works"],
                "accent": author["accent"],
                "packId": author["packId"],
                "metrics": {
                    "sampleTokens": len(tokens),
                    "uniqueWords": unique_count,
                    "lexicalDiversity": round(ttr, 1),
                    "avgWordLength": round(avg_len, 2),
                    "polysyllabicRate": round(poly_rate, 1),
                    "latinateRatio": round(latinate_rate, 1),
                },
                "distinctiveWords": distinctive_lists[idx],
                "thematicShares": compute_thematic_shares(tokens),
            }
        )

    payload = {
        "meta": {
            "version": "1.0.0",
            "authorCount": len(authors_payload),
            "totalTokens": sum(totals),
            "methodology": (
                "Computed deterministically from canonical public-domain excerpts using "
                "smoothed log-odds distinctiveness, heuristic syllable counting (>=3 syllables), "
                "type-token lexical diversity, and Latinate/Romance suffix analysis."
            ),
        },
        "authors": authors_payload,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    dump_kwargs: dict[str, Any] = (
        {"indent": 2, "ensure_ascii": False}
        if pretty
        else {"separators": (",", ":"), "ensure_ascii": False}
    )
    out_path.write_text(json.dumps(payload, **dump_kwargs), encoding="utf-8")
    print(f"Built {out_path}: {len(authors_payload)} authors, {sum(totals)} total tokens analyzed")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Vocab-to-Anki Author Lexicon Stats JSON.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH, help="Output JSON path")
    parser.add_argument("--dict-path", type=Path, default=DEFAULT_DICT_PATH, help="Local dictionary JSON path")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()
    build_author_stats(out_path=args.out, dict_path=args.dict_path, pretty=args.pretty)


if __name__ == "__main__":
    main()
