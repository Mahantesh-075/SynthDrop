import http.client
import json

STYLES = {
    "pop": (
        "105 BPM, electric piano, syncopated bass, dry snare, intimate original lead, restrained double harmony",
        True,
    ),
    "rap": (
        "138 BPM, sparse hats, deep tuned kick, short plucked motif, precise melodic rap, clear consonants",
        True,
    ),
    "folk": (
        "78 BPM, fingerpicked steel strings, low cello, soft room tone, close original voice, rising final refrain",
        True,
    ),
    "lofi": (
        "82 BPM, F minor, muted keys, swung drums, soft tape grain, round bass",
        False,
    ),
    "house": (
        "126 BPM, A minor, sidechained chords, four-on-the-floor kick, evolving arpeggio, melodic breakdown",
        False,
    ),
    "score": (
        "90 BPM, D minor, felt piano, slowly widening strings, low synth bed, quiet final cadence",
        False,
    ),
}
ART = {
    "abstract": "A translucent folded prism, deep indigo shadows and a single amber reflection. No typography.",
    "type": "A torn paper sun on a charcoal field. Reserve the upper third for manual title typesetting. No generated lettering.",
    "scene": "A hand-painted rooftop at dusk, one illuminated window, dusky cyan sky and warm terracotta details. No lettering.",
}


def prompts(style, theme, art):
    desc, vocal = STYLES[style]
    return {
        "prompt": f"{desc}. Theme: {theme}. Original composition. Resolve the last chord and leave two seconds of decay."
        + ("" if vocal else " Instrumental only."),
        "lyrics": "[Verse]\n<original verse>\n[Chorus]\n<original hook>\n[Verse]\n<second verse>\n[Chorus]\n<repeat hook>\n[Outro]"
        if vocal
        else "[inst]",
        "cover": f"Original square album art inspired by {theme}. {ART[art]} One clear focal point readable at thumbnail size. No logos, URLs, brand marks or signatures. Export flattened sRGB, 3000 x 3000 or larger.",
    }


def submit(spec):
    if not spec["lyrics"].strip() or "<" in spec["lyrics"]:
        raise ValueError("Replace lyric placeholders first.")
    payload = {k: spec[k] for k in ("prompt", "lyrics")}
    payload.update(task_type="text2music", audio_format="wav", batch_size=1)
    conn = http.client.HTTPConnection("127.0.0.1", 8001, timeout=60)
    try:
        conn.request(
            "POST",
            "/release_task",
            json.dumps(payload),
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(
                "Local ACE-Step rejected the request. Check its API version."
            )
        return json.loads(response.read())["data"]["task_id"]
    finally:
        conn.close()
