/* SPDX-License-Identifier: GPL-3.0-only WITH GPL-3.0-linking-exception */
/* Boot demo "Lumen Duo" for two FM-1 units.
 *
 * FM1_DEMO_ROLE (app/demo_role.h): 0 off, 1 unit A (drums + bass),
 * 2 unit B (keys, pad, arp, lead, bell). Both units load their half of the
 * song DEMO_START_MS after power-on and start the internal clock at the same
 * tempo, so two units switched on together play together.
 *
 * The song is ten 4-bar sections. Each track loops over 64 steps; the next
 * section is written in two halves while the other half plays: steps 0..47
 * once playback reaches step 48, steps 48..63 once the loop has wrapped.
 * Any key, button or encoder ends song mode: the current section keeps
 * looping and the instrument behaves as the normal groovebox. */
#include "instrument.h"
#include "demo_role.h"
#include <string.h>

#ifndef FM1_DEMO_ROLE
#define FM1_DEMO_ROLE 0
#endif

#if FM1_DEMO_ROLE == 0
void groove_demo_control(uint32_t now, unsigned input) { (void)now; (void)input; }
unsigned groove_demo_active(void) { return 0; }
#else

#ifndef DEMO_START_MS
#define DEMO_START_MS 1500U
#endif
struct demo_event { uint8_t step, note, velocity, low, high; };
struct demo_ref { uint16_t first; uint8_t count; };
#include "demo_song.inc"

void groove_preset_recipe(struct groove_preset *p, unsigned source, unsigned tone,
                          unsigned level, unsigned sends);

enum { DEMO_WAIT, DEMO_SONG, DEMO_FREE };
static unsigned demo_state, demo_section, demo_low_written, demo_attempts;

static void demo_cells(unsigned section, unsigned track, struct groove_step cells[GROOVE_STEPS])
{
    const struct demo_ref *r = &demo_song[section][track];
    memset(cells, 0, sizeof(struct groove_step) * GROOVE_STEPS);
    for (unsigned i = 0; i < r->count; ++i) {
        const struct demo_event *e = &demo_pool[r->first + i];
        struct groove_step *c = &cells[e->step & 63U];
        c->note = e->note;
        c->velocity = e->velocity;
        c->drums = (uint16_t)(e->low | (e->high << 8));
    }
}
static void demo_write(unsigned section, unsigned first, unsigned count)
{
    struct groove_step cells[GROOVE_STEPS];
    for (unsigned t = 0; t < DEMO_TRACKS; ++t) {
        demo_cells(section, t, cells);
        groove_sequence_replace(t, first, cells + first, count);
    }
}
static int demo_load(void)
{
    struct groove_project *p = groove_project_scratch();
    if (!p) return -1;
    /* Start from a factory arrangement for valid defaults, then replace it. */
    if (groove_factory_build(0, p)) return -1;
    memcpy(p->name, demo_name, sizeof p->name);
    p->tempo = DEMO_TEMPO;
    p->mute = (uint8_t)(255U << DEMO_TRACKS);
    p->solo = 0;
    p->sequence.swing = 6;
    p->effects[0] = demo_fx[0];
    p->effects[1] = FM1_DEMO_ROLE == 2 ? 135 : 134; /* 1/8 dotted, 1/8 */
    p->effects[2] = demo_fx[1];
    p->effects[3] = demo_fx[2];
    for (unsigned t = 0; t < GROOVE_TRACKS; ++t) {
        memset(&p->preset[t], 0, sizeof p->preset[t]);
        if (t < DEMO_TRACKS)
            groove_preset_recipe(&p->preset[t], demo_parts[t][0], demo_parts[t][1],
                                 demo_parts[t][2], demo_parts[t][3]);
        else
            groove_preset_recipe(&p->preset[t], GROOVE_PSG, 0, 100, 0);
        demo_cells(0, t < DEMO_TRACKS ? t : 0, p->step[t]);
        if (t >= DEMO_TRACKS) memset(p->step[t], 0, sizeof p->step[t]);
    }
    if (!groove_project_valid(p)) return -1;
    if (groove_project_apply(p)) return -1;
    groove_edit_forget_history();
    groove_project_clean();
    return 0;
}
static int demo_start(void)
{
    const uint8_t start = 0xfa;
    return groove_midi_local(&start, 1) ? -1 : 0;
}
unsigned groove_demo_active(void) { return demo_state == DEMO_SONG; }
void groove_demo_control(uint32_t now, unsigned input)
{
    if (demo_state == DEMO_FREE) return;
    if (demo_state == DEMO_WAIT) {
        if (input) { demo_state = DEMO_FREE; return; }   /* user skipped the demo */
        if (now < DEMO_START_MS) return;
        /* Respect an external-clock setup; the demo needs the internal clock. */
        if (groove_clock_mode() != GROOVE_CLOCK_INTERNAL || ++demo_attempts > 20) {
            demo_state = DEMO_FREE; return;
        }
        if (demo_load() || demo_start()) return;          /* retry next poll */
        demo_section = 0; demo_low_written = 0;
        demo_state = DEMO_SONG;
        return;
    }
    struct groove_view v;
    memset(&v, 0, sizeof v);
    groove_get_view(0, 0, &v);
    if (input || !v.playing) {
        /* Leave a whole section looping, never half of two sections. */
        if (demo_low_written) demo_write((demo_section + 1) % DEMO_SECTIONS, 48, 16);
        demo_state = DEMO_FREE;
        return;
    }
    unsigned position = v.play_step;
    if (!demo_low_written && position >= 48) {
        demo_write((demo_section + 1) % DEMO_SECTIONS, 0, 48);
        demo_low_written = 1;
    } else if (demo_low_written && position < 48) {
        demo_section = (demo_section + 1) % DEMO_SECTIONS;
        demo_write(demo_section, 48, 16);
        demo_low_written = 0;
        groove_project_clean(); /* song mode edits are not user edits */
    }
}
#endif
