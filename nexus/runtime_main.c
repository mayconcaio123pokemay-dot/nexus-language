/* Runtime do subconjunto Nexus ROM (Game Boy Color, C/GBDK).
   Recebe as tabelas geradas da NIR pelo backend_c_gbdk.py (mesma fonte
   .nx + .nxd do navegador e do APK) e roda o mundo vivo no console:
   entidade/estado/evento, pools fixos, carregamento por area, save SRAM.
   Adaptacoes de hardware estao declaradas no cabecalho do main.c gerado. */

#define ST_TITLE 0
#define ST_PLAY 1
#define ST_PAUSE 2
#define ST_MAP 3
#define ST_SHOP 4
#define ST_END 5

#define MAX_ENEMIES_AREA 16
#define ENEMY_POOL 6
#define MAX_PROJ 6
#define MAX_PARTICLES 8

/* Estado exposto (tambem lido pelo teste em emulador headless). */
uint8_t game_state;
uint8_t area_id;
int16_t player_x, player_y;
uint16_t player_hp, player_max_hp;
uint8_t player_level;
uint16_t player_xp, player_coins, player_fragments;
uint8_t player_potions;
uint16_t kills, purchases;
uint8_t boss_active, boss_phase, boss_dead;
uint16_t boss_hp;
uint8_t visited_mask, items_owned;
uint32_t frag_mask, coin_mask_lo, coin_mask_hi;
uint8_t secret_mask;

static int16_t cam_x;
static int16_t last_cam_tile;
static int16_t py_fp;          /* y em 1/16 px */
static int16_t vy_fp;
static int8_t facing, vx;
static uint8_t on_ground, jumps, invuln, attack_timer, attack_hit_done;
static uint8_t dash_timer, dash_cool, nova_timer, shake_timer;
static uint16_t energy, max_energy;
static uint8_t speed_bonus, magnet_on;
uint16_t frame_count;
static uint8_t hud_dirty;
uint8_t joy, joy_prev;
static char msg[21];
static uint8_t msg_timer;
static uint8_t shop_cursor;
static uint8_t end_shown;

/* Inimigos da area atual (pool fixo, ativacao por proximidade). */
static uint8_t e_type[MAX_ENEMIES_AREA];
static int16_t e_x[MAX_ENEMIES_AREA], e_y[MAX_ENEMIES_AREA];
static int16_t e_home[MAX_ENEMIES_AREA];
static uint16_t e_hp[MAX_ENEMIES_AREA];
static int8_t e_dir[MAX_ENEMIES_AREA];
static uint8_t e_timer[MAX_ENEMIES_AREA], e_hitcool[MAX_ENEMIES_AREA];
static uint8_t e_count;
static uint16_t enemy_dead_mask[8];

static int16_t boss_x, boss_y, boss_vy;
static uint8_t boss_timer, boss_shoot_timer, boss_summon_timer;
static int8_t boss_dir;

static int16_t pr_x[MAX_PROJ], pr_y[MAX_PROJ];
static int8_t pr_vx[MAX_PROJ], pr_vy[MAX_PROJ];
static uint8_t pr_on[MAX_PROJ];

static int16_t pa_x[MAX_PARTICLES], pa_y[MAX_PARTICLES];
static int8_t pa_vx[MAX_PARTICLES], pa_vy[MAX_PARTICLES];
static uint8_t pa_life[MAX_PARTICLES], pa_next;

static const AreaDef *cur_area = &AREAS[0];
static const AreaDef *area(void) { return cur_area; }

static int16_t iabs16(int16_t v) { return v < 0 ? -v : v; }
static uint8_t pressed(uint8_t b) { return (joy & b) && !(joy_prev & b); }

static void set_msg(const char *s) {
    uint8_t i;
    for (i = 0; i < 20 && s[i]; i++) msg[i] = s[i];
    msg[i] = 0;
    msg_timer = 180;
    hud_dirty = 1;
}

/* ---------------- texto / telas ---------------- */
/* Escrita direta na VRAM (durante o VBlank): as funcoes set_*_tiles do
   GBDK esperam blanking por tile e derrubariam o quadro abaixo de 60fps. */
static void tiles_fast(uint16_t base, uint8_t x, uint8_t y, uint8_t w,
                       uint8_t h, const uint8_t *tiles) {
    uint8_t row;
    for (row = 0; row < h; row++) {
        uint8_t *dst = (uint8_t *)(base + (y + row) * 32 + x);
        uint8_t i;
        for (i = 0; i < w; i++) dst[i] = tiles[row * w + i];
    }
}
static void bkg_tiles_fast(uint8_t x, uint8_t y, uint8_t w, uint8_t h,
                           const uint8_t *t) { tiles_fast(0x9800, x, y, w, h, t); }
static void bkg_attrs_fast(uint8_t x, uint8_t y, uint8_t w, uint8_t h,
                           const uint8_t *t) {
    VBK_REG = 1; tiles_fast(0x9800, x, y, w, h, t); VBK_REG = 0;
}
static void win_tiles_fast(uint8_t x, uint8_t y, uint8_t w, uint8_t h,
                           const uint8_t *t) { tiles_fast(0x9C00, x, y, w, h, t); }
static void win_attrs_fast(uint8_t x, uint8_t y, uint8_t w, uint8_t h,
                           const uint8_t *t) {
    VBK_REG = 1; tiles_fast(0x9C00, x, y, w, h, t); VBK_REG = 0;
}

static uint8_t glyph_tile(char c) {
    uint8_t i;
    for (i = 0; CHARSET[i]; i++) if (CHARSET[i] == c) return FONT_FIRST + i;
    return FONT_FIRST;
}
static void draw_text(uint8_t x, uint8_t y, const char *s, uint8_t pal) {
    uint8_t tiles[20], attrs[20], n = 0;
    while (s[n] && n < 20 && x + n < 20) {
        tiles[n] = glyph_tile(s[n]);
        attrs[n] = pal;
        n++;
    }
    if (n) {
        bkg_tiles_fast(x, y, n, 1, tiles);
        bkg_attrs_fast(x, y, n, 1, attrs);
    }
}
static void clear_screen(uint8_t pal) {
    uint8_t tiles[32], attrs[32], i, y;
    for (i = 0; i < 32; i++) { tiles[i] = TILE_BLANK; attrs[i] = pal; }
    for (y = 0; y < 18; y++) {
        bkg_tiles_fast(0, y, 32, 1, tiles);
        bkg_attrs_fast(0, y, 32, 1, attrs);
    }
    move_bkg(0, 0);
}
static void hide_all_sprites(void) {
    uint8_t i;
    for (i = 0; i < 40; i++) move_sprite(i, 0, 0);
}
static char *num_str(char *buf, uint16_t v) {
    char tmp[6];
    uint8_t n = 0, i = 0;
    if (v == 0) tmp[n++] = '0';
    while (v) { tmp[n++] = '0' + (v % 10); v /= 10; }
    while (n) buf[i++] = tmp[--n];
    buf[i] = 0;
    return buf;
}
static void draw_num(uint8_t x, uint8_t y, uint16_t v, uint8_t pal) {
    char buf[7];
    draw_text(x, y, num_str(buf, v), pal);
}

/* ---------------- som gerado por codigo ---------------- */
static const uint16_t NOTE_PERIOD[] = {
    1548, 1602, 1650, 1673, 1714, 1750, 1783, 1798, 1825, 1849, 1881, 1899
}; /* C4 D4 E4 F4 G4 A4 B4 C5 D5 E5 G5 A5 */
static const uint8_t MELODY[4][16] = {
    {0, 2, 4, 7, 4, 2, 0, 2, 5, 4, 2, 1, 2, 0, 255, 255},
    {4, 7, 9, 7, 4, 2, 4, 255, 5, 7, 9, 10, 9, 7, 4, 255},
    {0, 255, 3, 255, 2, 255, 0, 255, 5, 255, 3, 2, 1, 255, 0, 255},
    {7, 7, 9, 7, 5, 5, 4, 255, 7, 7, 10, 9, 7, 5, 4, 255}
};
static const uint8_t BOSS_MELODY[16] = {
    0, 0, 6, 0, 0, 5, 3, 0, 0, 0, 6, 0, 8, 6, 3, 1
};
static uint8_t music_step, music_timer, sfx_timer;

static void play_period(uint8_t ch, uint16_t period, uint8_t vol) {
    if (ch == 1) {
        NR11_REG = 0x80; NR12_REG = (vol << 4) | 0x03;
        NR13_REG = period & 0xFF; NR14_REG = 0x80 | (period >> 8);
    } else {
        NR21_REG = 0x80; NR22_REG = (vol << 4) | 0x03;
        NR23_REG = period & 0xFF; NR24_REG = 0x80 | (period >> 8);
    }
}
static void sfx(uint16_t period) {
    play_period(2, period, 10);
    sfx_timer = 8;
}
static void sfx_noise(void) {
    NR41_REG = 0x00; NR42_REG = 0xA3; NR43_REG = 0x55; NR44_REG = 0x80;
}
static void audio_init(void) {
    NR52_REG = 0x80; NR50_REG = 0x77; NR51_REG = 0xFF;
}
static void music_update(void) {
    uint8_t note;
    if (sfx_timer) sfx_timer--;
    if (++music_timer < (boss_active ? 10 : 15)) return;
    music_timer = 0;
    note = boss_active ? BOSS_MELODY[music_step & 15]
                       : MELODY[area()->theme][music_step & 15];
    if (note != 255) play_period(1, NOTE_PERIOD[note], 7);
    if ((music_step & 3) == 0 && !sfx_timer)
        play_period(2, NOTE_PERIOD[(music_step >> 2) & 3] - 500, 5);
    music_step++;
}

/* ---------------- save em SRAM ---------------- */
#define SAVE_ADDR ((uint8_t *)0xA000)
static uint16_t save_checksum(const uint8_t *p, uint8_t n) {
    uint16_t s = 0x4E58;
    uint8_t i;
    for (i = 0; i < n; i++) s = (s << 1) + s + p[i];
    return s;
}
static void save_game(void) {
    uint8_t buf[48];
    uint8_t i;
    uint16_t ck;
    memset(buf, 0, sizeof(buf));
    buf[0] = 'N'; buf[1] = 'X'; buf[2] = 'R'; buf[3] = 'P';
    buf[4] = RULE_SAVE_VERSION;
    buf[5] = area_id;
    buf[6] = player_hp & 0xFF; buf[7] = player_hp >> 8;
    buf[8] = player_max_hp & 0xFF; buf[9] = player_max_hp >> 8;
    buf[10] = max_energy & 0xFF; buf[11] = max_energy >> 8;
    buf[12] = player_level;
    buf[13] = player_xp & 0xFF; buf[14] = player_xp >> 8;
    buf[15] = player_coins & 0xFF; buf[16] = player_coins >> 8;
    buf[17] = player_fragments & 0xFF; buf[18] = player_fragments >> 8;
    buf[19] = player_potions;
    buf[20] = kills & 0xFF; buf[21] = kills >> 8;
    buf[22] = purchases & 0xFF; buf[23] = purchases >> 8;
    buf[24] = visited_mask; buf[25] = items_owned;
    buf[26] = boss_dead; buf[27] = speed_bonus; buf[28] = magnet_on;
    for (i = 0; i < 4; i++) buf[29 + i] = (frag_mask >> (8 * i)) & 0xFF;
    for (i = 0; i < 4; i++) buf[33 + i] = (coin_mask_lo >> (8 * i)) & 0xFF;
    for (i = 0; i < 4; i++) buf[37 + i] = (coin_mask_hi >> (8 * i)) & 0xFF;
    buf[41] = secret_mask;
    ck = save_checksum(buf, 46);
    buf[46] = ck & 0xFF; buf[47] = ck >> 8;
    ENABLE_RAM;
    SWITCH_RAM(0);
    for (i = 0; i < 48; i++) SAVE_ADDR[i] = buf[i];
    DISABLE_RAM;
}
static uint8_t save_exists(void) {
    uint8_t ok;
    ENABLE_RAM; SWITCH_RAM(0);
    ok = SAVE_ADDR[0] == 'N' && SAVE_ADDR[1] == 'X' &&
         SAVE_ADDR[2] == 'R' && SAVE_ADDR[3] == 'P';
    DISABLE_RAM;
    return ok;
}
static uint8_t load_game(void) {
    uint8_t buf[48];
    uint8_t i;
    uint16_t ck;
    if (!save_exists()) return 0;
    ENABLE_RAM; SWITCH_RAM(0);
    for (i = 0; i < 48; i++) buf[i] = SAVE_ADDR[i];
    DISABLE_RAM;
    ck = save_checksum(buf, 46);
    if (ck != (buf[46] | (buf[47] << 8))) return 0;
    if (buf[4] != RULE_SAVE_VERSION) return 0;
    area_id = buf[5] < N_AREAS ? buf[5] : 0;
    player_hp = buf[6] | (buf[7] << 8);
    player_max_hp = buf[8] | (buf[9] << 8);
    max_energy = buf[10] | (buf[11] << 8);
    player_level = buf[12];
    player_xp = buf[13] | (buf[14] << 8);
    player_coins = buf[15] | (buf[16] << 8);
    player_fragments = buf[17] | (buf[18] << 8);
    player_potions = buf[19];
    kills = buf[20] | (buf[21] << 8);
    purchases = buf[22] | (buf[23] << 8);
    visited_mask = buf[24]; items_owned = buf[25];
    boss_dead = buf[26]; speed_bonus = buf[27]; magnet_on = buf[28];
    frag_mask = 0; coin_mask_lo = 0; coin_mask_hi = 0;
    for (i = 0; i < 4; i++) frag_mask |= ((uint32_t)buf[29 + i]) << (8 * i);
    for (i = 0; i < 4; i++) coin_mask_lo |= ((uint32_t)buf[33 + i]) << (8 * i);
    for (i = 0; i < 4; i++) coin_mask_hi |= ((uint32_t)buf[37 + i]) << (8 * i);
    secret_mask = buf[41];
    energy = max_energy;
    sync_collect_flags();
    return 1;
}
static void new_game(void) {
    uint8_t i;
    area_id = 0;
    player_hp = player_max_hp = 100;
    max_energy = energy = 100;
    player_level = 1; player_xp = 0; player_coins = 0;
    player_fragments = 0; player_potions = 2;
    kills = 0; purchases = 0;
    visited_mask = 1; items_owned = 0; boss_dead = 0;
    speed_bonus = 0; magnet_on = 0;
    frag_mask = 0; coin_mask_lo = 0; coin_mask_hi = 0; secret_mask = 0;
    end_shown = 0;
    for (i = 0; i < 8; i++) enemy_dead_mask[i] = 0;
}

/* ---------------- mundo: tiles, camera, HUD ---------------- */
/* Flags de coleta em RAM: testar bit de mascara 32 bits a cada tile
   custaria segundos de CPU no GBC; a mascara so vive no save. */
static uint8_t frag_flag[32], coin_flag[64], secret_flag[8];
static void sync_collect_flags(void) {
    uint8_t i;
    for (i = 0; i < 32; i++) frag_flag[i] = (frag_mask >> i) & 1;
    for (i = 0; i < 32; i++) coin_flag[i] = (coin_mask_lo >> i) & 1;
    for (i = 0; i < 32; i++) coin_flag[32 + i] = (coin_mask_hi >> i) & 1;
    for (i = 0; i < 8; i++) secret_flag[i] = (secret_mask >> i) & 1;
}
static uint8_t frag_taken(uint8_t idx) { return frag_flag[idx]; }
static uint8_t coin_taken(uint8_t idx) { return coin_flag[idx]; }
static uint8_t secret_taken(uint8_t idx) { return secret_flag[idx]; }

static void draw_column(int16_t tx) {
    const AreaDef *a = cur_area;
    uint8_t tiles[16], attrs[16], ty, i;
    const PointDef *pt;
    if (tx < 0 || tx >= a->width_tiles) {
        for (ty = 0; ty < 16; ty++) {
            tiles[ty] = TILE_BRICK; attrs[ty] = 1;
        }
    } else {
        const uint8_t *src = &AREA_TILEMAPS[a->tile_off + (tx << 4)];
        const uint8_t *spal = &AREA_TILEPALS[a->tile_off + (tx << 4)];
        for (ty = 0; ty < 16; ty++) {
            tiles[ty] = src[ty]; attrs[ty] = spal[ty];
        }
        pt = &FRAGS[a->frag_off];
        for (i = 0; i < a->nfrag; i++, pt++)
            if ((pt->x >> 3) == tx && !frag_flag[a->frag_off + i]) {
                tiles[pt->y >> 3] = TILE_FRAGMENT;
                attrs[pt->y >> 3] = 3;
            }
        pt = &COINS[a->coin_off];
        for (i = 0; i < a->ncoin; i++, pt++)
            if ((pt->x >> 3) == tx && !coin_flag[a->coin_off + i]) {
                tiles[pt->y >> 3] = TILE_COIN;
                attrs[pt->y >> 3] = 3;
            }
        pt = &SECRETS[a->secret_off];
        for (i = 0; i < a->nsecret; i++, pt++)
            if ((pt->x >> 3) == tx && !secret_flag[a->secret_off + i]) {
                tiles[pt->y >> 3] = TILE_SECRET;
                attrs[pt->y >> 3] = 3;
            }
    }
    bkg_tiles_fast(tx & 31, 0, 1, 16, tiles);
    bkg_attrs_fast(tx & 31, 0, 1, 16, attrs);
}
static int16_t pending_cols[4];
static uint8_t pending_n;
static void queue_column(int16_t tx) {
    uint8_t i;
    for (i = 0; i < pending_n; i++) if (pending_cols[i] == tx) return;
    if (pending_n < 4) pending_cols[pending_n++] = tx;
}
static void drain_pending_columns(void) {
    uint8_t i;
    for (i = 0; i < pending_n; i++) draw_column(pending_cols[i]);
    pending_n = 0;
}
static void redraw_point_tile(int16_t x, int16_t y) {
    (void)y;
    queue_column(x >> 3);
}
static void apply_theme(void) {
    set_bkg_palette(0, 5, (const palette_color_t *)
                    &THEME_PALS[area()->theme * 20]);
}
static void update_camera(uint8_t force) {
    int16_t want = player_x + 8 - 80;
    int16_t max_cam = area()->width - 160;
    int16_t tile;
    if (max_cam < 0) max_cam = 0;
    if (want < 0) want = 0;
    if (want > max_cam) want = max_cam;
    cam_x = want;
    tile = cam_x >> 3;
    if (force) {
        int16_t t;
        for (t = tile - 1; t < tile + 21; t++) draw_column(t);
    } else if (tile > last_cam_tile) {
        queue_column(tile + 20);
    } else if (tile < last_cam_tile) {
        queue_column(tile - 1);
    }
    last_cam_tile = tile;
    move_bkg(cam_x & 0xFF, shake_timer ? (frame_count & 1) : 0);
}
static void hud_append(char *line, uint8_t *pos, const char *s) {
    while (*s && *pos < 20) line[(*pos)++] = *s++;
}
static void hud_append_num(char *line, uint8_t *pos, uint16_t v) {
    char nb[7];
    hud_append(line, pos, num_str(nb, v));
}
static void hud_draw(void) {
    char line[21];
    uint8_t i, pos = 0;
    for (i = 0; i < 20; i++) line[i] = ' ';
    line[20] = 0;
    /* linha 1 compacta e limitada a 20 colunas: HP, moedas, fragmentos */
    hud_append(line, &pos, "HP");
    hud_append_num(line, &pos, player_hp);
    hud_append(line, &pos, " M");
    hud_append_num(line, &pos, player_coins);
    hud_append(line, &pos, " F");
    hud_append_num(line, &pos, player_fragments);
    hud_append(line, &pos, "/");
    hud_append_num(line, &pos, RULE_FRAGMENTS_TOTAL);
    {
        uint8_t tiles[20], attrs[20];
        for (i = 0; i < 20; i++) {
            tiles[i] = glyph_tile(line[i]); attrs[i] = 4;
        }
        win_tiles_fast(0, 0, 20, 1, tiles);
        win_attrs_fast(0, 0, 20, 1, attrs);
        if (msg_timer) {
            for (i = 0; i < 20; i++) {
                tiles[i] = glyph_tile(msg[i] ? msg[i] : ' ');
                attrs[i] = 4;
            }
        } else {
            /* linha 2 sem mensagem: energia, nivel, pocoes */
            pos = 0;
            for (i = 0; i < 20; i++) line[i] = ' ';
            hud_append(line, &pos, "EN");
            hud_append_num(line, &pos, energy);
            hud_append(line, &pos, " NV");
            hud_append_num(line, &pos, player_level);
            hud_append(line, &pos, " POC");
            hud_append_num(line, &pos, player_potions);
            for (i = 0; i < 20; i++) {
                tiles[i] = glyph_tile(line[i]); attrs[i] = 4;
            }
        }
        win_tiles_fast(0, 1, 20, 1, tiles);
        win_attrs_fast(0, 1, 20, 1, attrs);
    }
    hud_dirty = 0;
}

/* ---------------- area / entidades ---------------- */
static void load_area(uint8_t id, int16_t px, int16_t py) {
    uint8_t i;
    DISPLAY_OFF;
    area_id = id;
    cur_area = &AREAS[id];
    visited_mask |= (1 << id);
    player_x = px;
    player_y = py;
    py_fp = py << 4;
    vy_fp = 0;
    e_count = area()->nenemy;
    for (i = 0; i < e_count; i++) {
        const EnemyDef *d = &ENEMIES[area()->enemy_off + i];
        e_type[i] = d->type;
        e_x[i] = d->x; e_home[i] = d->x;
        e_y[i] = d->type == 3 ? d->y : d->y;
        e_hp[i] = (enemy_dead_mask[id] >> i) & 1 ? 0 : d->hp;
        e_dir[i] = (i & 1) ? 1 : -1;
        e_timer[i] = 0; e_hitcool[i] = 0;
    }
    for (i = 0; i < MAX_PROJ; i++) pr_on[i] = 0;
    for (i = 0; i < MAX_PARTICLES; i++) pa_life[i] = 0;
    sync_collect_flags();
    boss_active = 0;
    boss_hp = boss_dead ? 0 : BOSS_HP;
    boss_phase = 1;
    boss_x = BOSS_X; boss_y = BOSS_Y; boss_vy = 0; boss_dir = -1;
    boss_timer = 0; boss_shoot_timer = 90; boss_summon_timer = 300;
    apply_theme();
    update_camera(1);
    set_msg(AREA_NAMES[id]);
    hud_dirty = 1;
    hud_draw();
    DISPLAY_ON;
}
static void spawn_particles(int16_t x, int16_t y, uint8_t n) {
    uint8_t i;
    for (i = 0; i < n; i++) {
        uint8_t s = pa_next;
        pa_next = (pa_next + 1) & (MAX_PARTICLES - 1);
        pa_x[s] = x; pa_y[s] = y;
        pa_vx[s] = (int8_t)((frame_count + i * 3) % 5) - 2;
        pa_vy[s] = -(int8_t)((frame_count + i) % 3) - 1;
        pa_life[s] = 18 + (i * 2);
    }
}
static uint8_t unlocked(uint8_t idx) {
    return player_level >= UNLOCKS[idx].level;
}
static void gain_xp(uint16_t amount) {
    uint8_t i;
    player_xp += amount;
    for (i = 0; i < N_UNLOCKS; i++) {
        if (player_level < UNLOCKS[i].level &&
            player_xp >= UNLOCKS[i].xp) {
            player_level = UNLOCKS[i].level;
            set_msg("DESBLOQUEOU!");
            sfx(1899);
            spawn_particles(player_x + 8, player_y, 8);
            save_game();
        }
    }
    while (player_xp >= (uint16_t)(SYS_XP_CURVE * player_level) &&
           player_level < 9 && player_level >= UNLOCKS[N_UNLOCKS - 1].level)
        player_level++;
    hud_dirty = 1;
}
static uint16_t mission_progress(uint8_t idx) {
    switch (MISSIONS[idx].kind) {
        case 0: return player_fragments;
        case 1: return player_coins;
        case 2: return kills;
        case 3: {
            uint8_t i, n = 0;
            for (i = 0; i < N_SECRETS; i++) if (secret_taken(i)) n++;
            return n;
        }
        case 4: {
            uint8_t i, n = 0;
            for (i = 0; i < N_AREAS; i++)
                if (visited_mask & (1 << i)) n++;
            return n;
        }
        default: return purchases;
    }
}
static uint8_t mission_done(uint8_t idx) {
    if (MISSIONS[idx].main_mission)
        return player_fragments >= MISSIONS[idx].goal && boss_dead;
    return mission_progress(idx) >= MISSIONS[idx].goal;
}

/* ---------------- combate ---------------- */
static void hurt_player(uint8_t dmg, int8_t from_dir) {
    if (invuln || dash_timer) return;
    if (player_hp > dmg) player_hp -= dmg; else player_hp = 0;
    invuln = 60;
    shake_timer = 8;
    vy_fp = -32;
    player_x += from_dir * 6;
    sfx_noise();
    spawn_particles(player_x + 8, player_y + 8, 4);
    hud_dirty = 1;
    if (player_hp == 0) {
        set_msg("VOCE CAIU! VOLTOU");
        player_hp = player_max_hp;
        player_coins = player_coins - player_coins / 10;
        load_area(area_id, area()->spawnx, area()->spawny);
        save_game();
    }
}
static void kill_enemy(uint8_t i) {
    e_hp[i] = 0;
    if (i < area()->nenemy) enemy_dead_mask[area_id] |= (1 << i);
    kills++;
    player_coins += 3;
    gain_xp(15);
    spawn_particles(e_x[i] + 8, e_y[i] + 8, 6);
    sfx(1650);
    hud_dirty = 1;
}
static void damage_enemy(uint8_t i, uint16_t dmg) {
    if (!e_hp[i] || e_hitcool[i]) return;
    e_hitcool[i] = 10;
    if (e_hp[i] > dmg) e_hp[i] -= dmg;
    else { kill_enemy(i); return; }
    e_x[i] += facing * 4;
    sfx(1714);
    spawn_particles(e_x[i] + 8, e_y[i] + 8, 3);
}
static void damage_boss(uint16_t dmg) {
    if (!boss_active || boss_dead) return;
    if (boss_hp > dmg) boss_hp -= dmg;
    else {
        boss_hp = 0; boss_dead = 1; boss_active = 0;
        kills++;
        gain_xp(200);
        player_coins += 100;
        spawn_particles(boss_x + 16, boss_y + 16, 8);
        shake_timer = 20;
        sfx(1899);
        set_msg("GUARDIAO DERROTADO!");
        save_game();
        hud_dirty = 1;
        return;
    }
    boss_phase = boss_hp > (BOSS_HP * 2 / 3) ? 1
               : boss_hp > (BOSS_HP / 3) ? 2 : 3;
    sfx(1602);
    spawn_particles(boss_x + 16, boss_y + 16, 3);
    hud_dirty = 1;
}
static void fire_projectile(int16_t x, int16_t y, int8_t vx_, int8_t vy_) {
    uint8_t i;
    for (i = 0; i < MAX_PROJ; i++) {
        if (!pr_on[i]) {
            pr_on[i] = 1; pr_x[i] = x; pr_y[i] = y;
            pr_vx[i] = vx_; pr_vy[i] = vy_;
            return;
        }
    }
}

/* ---------------- jogador ---------------- */
static uint8_t rect_overlap(int16_t ax, int16_t ay, int16_t aw, int16_t ah,
                            int16_t bx, int16_t by, int16_t bw, int16_t bh) {
    return ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by;
}
static void player_physics(void) {
    const AreaDef *a = area();
    uint8_t i;
    int16_t old_y = player_y;
    player_x += vx;
    if (player_x < 0) player_x = 0;
    if (player_x > a->width - 16) player_x = a->width - 16;
    vy_fp += 3;
    if (vy_fp > 64) vy_fp = 64;
    py_fp += vy_fp;
    player_y = py_fp >> 4;
    on_ground = 0;
    for (i = 0; i < a->nplat; i++) {
        const PlatDef *p = &PLATS[a->plat_off + i];
        if (player_x + 12 > p->x && player_x + 4 < p->x + p->w) {
            if (vy_fp >= 0 && old_y + 16 <= p->y + 4 &&
                player_y + 16 >= p->y) {
                player_y = p->y - 16;
                py_fp = player_y << 4;
                vy_fp = 0;
                on_ground = 1;
                jumps = 0;
            }
        }
    }
    if (player_y > 130) { /* rede de seguranca: nunca cai do mundo */
        player_y = 97; py_fp = player_y << 4; vy_fp = 0; on_ground = 1;
    }
}
static void collect_update(void) {
    const AreaDef *a = area();
    uint8_t i;
    int16_t cx = player_x + 8, cy = player_y + 8;
    int16_t coin_radius = magnet_on ? 30 : 13;
    for (i = 0; i < a->nfrag; i++) {
        const PointDef *p = &FRAGS[a->frag_off + i];
        if (!frag_taken(a->frag_off + i) &&
            iabs16(cx - (p->x + 4)) < 14 && iabs16(cy - (p->y + 4)) < 16) {
            frag_mask |= (1UL << (a->frag_off + i));
            frag_flag[a->frag_off + i] = 1;
            player_fragments++;
            gain_xp(10);
            set_msg("FRAGMENTO!");
            sfx(1849);
            spawn_particles(p->x, p->y, 5);
            redraw_point_tile(p->x, p->y);
            save_game();
            hud_dirty = 1;
        }
    }
    for (i = 0; i < a->ncoin; i++) {
        const PointDef *p = &COINS[a->coin_off + i];
        if (!coin_taken(a->coin_off + i) &&
            iabs16(cx - (p->x + 4)) < coin_radius &&
            iabs16(cy - (p->y + 4)) < coin_radius + 2) {
            if (a->coin_off + i < 32)
                coin_mask_lo |= (1UL << (a->coin_off + i));
            else
                coin_mask_hi |= (1UL << (a->coin_off + i - 32));
            coin_flag[a->coin_off + i] = 1;
            player_coins += SYS_COIN_VALUE;
            sfx(1881);
            redraw_point_tile(p->x, p->y);
            hud_dirty = 1;
        }
    }
    for (i = 0; i < a->nsecret; i++) {
        const PointDef *p = &SECRETS[a->secret_off + i];
        if (!secret_taken(a->secret_off + i) &&
            iabs16(cx - (p->x + 4)) < 14 && iabs16(cy - (p->y + 4)) < 16) {
            secret_mask |= (1 << (a->secret_off + i));
            secret_flag[a->secret_off + i] = 1;
            set_msg("SEGREDO!");
            gain_xp(25);
            sfx(1899);
            spawn_particles(p->x, p->y, 8);
            redraw_point_tile(p->x, p->y);
            save_game();
            hud_dirty = 1;
        }
    }
}
static void interact_update(void) {
    const AreaDef *a = area();
    uint8_t i;
    if (!pressed(J_UP)) return;
    for (i = 0; i < a->nportal; i++) {
        const PortalDef *p = &PORTALS[a->portal_off + i];
        if (iabs16(player_x - p->x) < 20 && iabs16(player_y - p->y) < 28) {
            uint8_t dest = p->to;
            const AreaDef *da = &AREAS[dest];
            int16_t dx = da->spawnx, dy = da->spawny;
            uint8_t j;
            for (j = 0; j < da->nportal; j++) {
                const PortalDef *back = &PORTALS[da->portal_off + j];
                if (back->to == area_id) {
                    dx = back->x + (back->x < da->width / 2 ? 24 : -24);
                    dy = back->y;
                }
            }
            sfx(1798);
            save_game();
            load_area(dest, dx, dy);
            return;
        }
    }
    if (a->shopx > 0 && iabs16(player_x - a->shopx) < 28 &&
        iabs16(player_y - (a->shopy - 16)) < 32) {
        game_state = ST_SHOP;
        shop_cursor = 0;
        sfx(1750);
    }
}
static void player_update(void) {
    int8_t speed = 2 + speed_bonus;
    vx = 0;
    if (joy & J_LEFT) { vx = -speed; facing = -1; }
    if (joy & J_RIGHT) { vx = speed; facing = 1; }
    if (dash_timer) {
        vx = facing * 5;
        dash_timer--;
        if ((frame_count & 1) == 0)
            spawn_particles(player_x + 8, player_y + 12, 1);
    }
    if (pressed(J_A) && !(joy & J_B)) {
        if (on_ground || jumps == 0) {
            vy_fp = -64; jumps = 1; on_ground = 0;
            sfx(1714);
            spawn_particles(player_x + 8, player_y + 16, 2);
        } else if (jumps == 1 && unlocked(0)) {
            vy_fp = -60; jumps = 2;
            sfx(1825);
            spawn_particles(player_x + 8, player_y + 16, 4);
        }
    }
    if (pressed(J_SELECT) && unlocked(1) && !dash_cool && energy >= 15) {
        dash_timer = 10; dash_cool = 30; energy -= 15;
        sfx(1650); hud_dirty = 1;
    }
    if (dash_cool) dash_cool--;
    if (pressed(J_B) && !(joy & J_A) && !attack_timer) {
        attack_timer = 12;
        attack_hit_done = 0;
        sfx(1673);
    }
    if (pressed(J_A) && (joy & J_B) && unlocked(2) && energy >= 30 &&
        !nova_timer) {
        uint8_t i;
        energy -= 30;
        nova_timer = 16;
        shake_timer = 6;
        sfx_noise();
        spawn_particles(player_x + 8, player_y + 8, 8);
        for (i = 0; i < e_count; i++)
            if (e_hp[i] && iabs16(e_x[i] - player_x) < 56 &&
                iabs16(e_y[i] - player_y) < 48)
                damage_enemy(i, SYS_ATTACK_DAMAGE * 2);
        if (boss_active && iabs16(boss_x - player_x) < 72)
            damage_boss(SYS_ATTACK_DAMAGE * 2);
        hud_dirty = 1;
    }
    if (pressed(J_DOWN) && player_potions && player_hp < player_max_hp) {
        player_potions--;
        player_hp += 40;
        if (player_hp > player_max_hp) player_hp = player_max_hp;
        set_msg("POCAO USADA");
        sfx(1750);
        hud_dirty = 1;
    }
    if (attack_timer) {
        int16_t hx = facing > 0 ? player_x + 12 : player_x - 14;
        uint8_t i;
        attack_timer--;
        if (!attack_hit_done) {
            for (i = 0; i < e_count; i++) {
                if (e_hp[i] && rect_overlap(hx, player_y, 16, 16,
                                            e_x[i], e_y[i], 16, 16)) {
                    damage_enemy(i, SYS_ATTACK_DAMAGE);
                    attack_hit_done = 1;
                }
            }
            if (boss_active &&
                rect_overlap(hx, player_y, 16, 16, boss_x, boss_y, 32, 32)) {
                damage_boss(SYS_ATTACK_DAMAGE);
                attack_hit_done = 1;
            }
        }
    }
    if (nova_timer) nova_timer--;
    if (invuln) invuln--;
    if (shake_timer) shake_timer--;
    if ((frame_count & 7) == 0 && energy < max_energy) {
        energy++;
        hud_dirty = 1;
    }
    player_physics();
    collect_update();
    interact_update();
}

/* ---------------- inimigos e chefao ---------------- */
static void enemies_update(void) {
    uint8_t i, active = 0;
    for (i = 0; i < e_count; i++) {
        int16_t dist;
        if (!e_hp[i]) continue;
        if (e_hitcool[i]) e_hitcool[i]--;
        dist = e_x[i] - player_x;
        if (iabs16(dist) > 220) continue;
        if (++active > ENEMY_POOL && e_type[i] != 3) {
            /* pool cheio: espera a vez (declarado, nao removido) */
        }
        switch (e_type[i]) {
            case 0: /* patrulha */
                e_x[i] += e_dir[i];
                if (iabs16(e_x[i] - e_home[i]) > 40) e_dir[i] = -e_dir[i];
                break;
            case 1: /* perseguidor */
                if (iabs16(dist) < 110) {
                    e_dir[i] = dist > 0 ? -1 : 1;
                    if ((frame_count & 1) == 0 || iabs16(dist) < 50)
                        e_x[i] += e_dir[i];
                    if (iabs16(dist) < 26 && (frame_count % 50) == 0)
                        e_y[i] -= 2;
                } else {
                    e_x[i] += e_dir[i];
                    if (iabs16(e_x[i] - e_home[i]) > 32) e_dir[i] = -e_dir[i];
                }
                break;
            case 2: /* atirador */
                e_dir[i] = dist > 0 ? -1 : 1;
                if (++e_timer[i] > 100 && iabs16(dist) < 140) {
                    e_timer[i] = 0;
                    fire_projectile(e_x[i] + 8, e_y[i] + 6,
                                    e_dir[i] * 2, 0);
                    sfx(1548);
                }
                break;
            default: /* voador */
                e_x[i] += e_dir[i];
                if (iabs16(e_x[i] - e_home[i]) > 56) e_dir[i] = -e_dir[i];
                if (iabs16(dist) < 90 && (frame_count & 3) == 0)
                    e_x[i] += dist > 0 ? -1 : 1;
                e_y[i] += ((frame_count + i * 9) & 31) < 16 ? 1 : -1;
                if (e_y[i] < 12) e_y[i] = 12;
                if (e_y[i] > 84) e_y[i] = 84;
                break;
        }
        if (rect_overlap(player_x + 2, player_y + 2, 12, 14,
                         e_x[i] + 2, e_y[i] + 2, 12, 14))
            hurt_player(10 + e_type[i] * 3, dist > 0 ? -1 : 1);
    }
    for (i = 0; i < MAX_PROJ; i++) {
        if (!pr_on[i]) continue;
        pr_x[i] += pr_vx[i];
        pr_y[i] += pr_vy[i];
        if (pr_x[i] < cam_x - 16 || pr_x[i] > cam_x + 176 ||
            pr_y[i] < 0 || pr_y[i] > 128) { pr_on[i] = 0; continue; }
        if (rect_overlap(player_x + 2, player_y + 2, 12, 14,
                         pr_x[i], pr_y[i], 8, 8)) {
            pr_on[i] = 0;
            hurt_player(12, pr_vx[i] > 0 ? 1 : -1);
        }
    }
}
static void boss_update(void) {
    if (area_id != BOSS_AREA || boss_dead) return;
    if (!boss_active) {
        if (player_x > BOSS_X - 190) {
            boss_active = 1;
            set_msg("O GUARDIAO ACORDOU!");
            sfx_noise();
            shake_timer = 12;
        }
        return;
    }
    boss_dir = player_x < boss_x ? -1 : 1;
    boss_timer++;
    if (boss_y < BOSS_Y) {
        boss_vy += 1;
        boss_y += boss_vy;
        if (boss_y >= BOSS_Y) {
            boss_y = BOSS_Y; boss_vy = 0;
            shake_timer = 8;
            sfx_noise();
            spawn_particles(boss_x + 16, boss_y + 32, 6);
            if (iabs16(player_x - boss_x) < 44 && on_ground)
                hurt_player(16, boss_dir);
        }
    } else {
        uint8_t step = boss_phase == 1 ? 1 : 2;
        if ((frame_count % (boss_phase == 3 ? 2 : 3)) != 0)
            boss_x += boss_dir * step;
        if (iabs16(player_x - boss_x) < 52 && boss_timer > 80) {
            boss_timer = 0;
            boss_vy = -7;
            boss_y -= 1;
        }
    }
    if (boss_x < area()->width - 340) boss_x = area()->width - 340;
    if (boss_x > area()->width - 40) boss_x = area()->width - 40;
    if (boss_phase >= 2 && --boss_shoot_timer == 0) {
        boss_shoot_timer = boss_phase == 2 ? 80 : 55;
        fire_projectile(boss_x + 16, boss_y + 12, boss_dir * 2, 0);
        if (boss_phase == 3)
            fire_projectile(boss_x + 16, boss_y + 20, boss_dir * 2, 1);
        sfx(1548);
    }
    if (boss_phase == 3 && --boss_summon_timer == 0) {
        boss_summon_timer = 300;
        if (e_count < MAX_ENEMIES_AREA) {
            uint8_t i = e_count++;
            e_type[i] = 0;
            e_x[i] = boss_x - 32; e_home[i] = e_x[i];
            e_y[i] = 97; e_hp[i] = 60; e_dir[i] = -1;
            e_timer[i] = 0; e_hitcool[i] = 0;
            set_msg("O GUARDIAO CHAMOU AJUDA");
        }
    }
    if (rect_overlap(player_x + 2, player_y + 2, 12, 14,
                     boss_x + 4, boss_y + 4, 24, 28))
        hurt_player(18, boss_dir);
    if ((frame_count & 31) == 0) hud_dirty = 1;
}

/* ---------------- desenho de sprites ---------------- */
static void draw_char(uint8_t slot, int16_t x, int16_t y, uint8_t tile,
                      uint8_t pal, uint8_t flip) {
    int16_t sx_ = x - cam_x, sy_ = y;
    uint8_t prop = pal | (flip ? S_FLIPX : 0);
    if (sx_ < -16 || sx_ > 160) {
        move_sprite(slot, 0, 0);
        move_sprite(slot + 1, 0, 0);
        return;
    }
    set_sprite_tile(slot, flip ? tile + 2 : tile);
    set_sprite_prop(slot, prop);
    move_sprite(slot, (uint8_t)(sx_ + 8), (uint8_t)(sy_ + 16));
    set_sprite_tile(slot + 1, flip ? tile : tile + 2);
    set_sprite_prop(slot + 1, prop);
    move_sprite(slot + 1, (uint8_t)(sx_ + 16), (uint8_t)(sy_ + 16));
}
static void draw_sprites(void) {
    uint8_t i, slot, tile;
    /* jogador: slots 0-1 (pisca quando invulneravel) */
    if (invuln && (frame_count & 2)) {
        move_sprite(0, 0, 0); move_sprite(1, 0, 0);
    } else {
        if (attack_timer > 4) tile = SPR_PLAYER_ATTACK;
        else if (!on_ground) tile = SPR_PLAYER_JUMP;
        else if (vx) tile = (frame_count & 8) ? SPR_PLAYER_RUN1
                                              : SPR_PLAYER_RUN2;
        else tile = SPR_PLAYER_IDLE;
        draw_char(0, player_x, player_y, tile, 0, facing < 0);
    }
    /* golpe / nova: slot 2 */
    if (nova_timer) {
        set_sprite_tile(2, SPR_NOVA);
        set_sprite_prop(2, 4);
        move_sprite(2, (uint8_t)(player_x - cam_x + 8),
                    (uint8_t)(player_y + 16));
    } else if (attack_timer) {
        set_sprite_tile(2, SPR_SLASH);
        set_sprite_prop(2, 4 | (facing < 0 ? S_FLIPX : 0));
        move_sprite(2, (uint8_t)(player_x - cam_x + 8 + facing * 12),
                    (uint8_t)(player_y + 16));
    } else move_sprite(2, 0, 0);
    /* inimigos: slots 3..14 (pool de 6 desenhados perto da camera) */
    slot = 3;
    for (i = 0; i < e_count && slot < 15; i++) {
        if (!e_hp[i]) continue;
        if (iabs16(e_x[i] - player_x) > 200) continue;
        switch (e_type[i]) {
            case 0: tile = SPR_ENEMY_PATROL; break;
            case 1: tile = SPR_ENEMY_CHASER; break;
            case 2: tile = SPR_ENEMY_SHOOTER; break;
            default: tile = (frame_count & 8) ? SPR_ENEMY_FLYER
                                              : SPR_ENEMY_FLYER2; break;
        }
        if (!(e_hitcool[i] && (frame_count & 2)))
            draw_char(slot, e_x[i], e_y[i], tile,
                      e_type[i] == 3 ? 5 : (e_type[i] == 1 ? 2 : 1),
                      e_dir[i] > 0);
        else {
            move_sprite(slot, 0, 0); move_sprite(slot + 1, 0, 0);
        }
        slot += 2;
    }
    for (; slot < 15; slot++) move_sprite(slot, 0, 0);
    /* chefao 32x32: slots 15..22 */
    if (area_id == BOSS_AREA && !boss_dead &&
        iabs16(boss_x - player_x) < 220) {
        uint8_t tx, ty, s = 15;
        for (ty = 0; ty < 2; ty++) {
            for (tx = 0; tx < 4; tx++) {
                int16_t sx_ = boss_x + tx * 8 - cam_x;
                set_sprite_tile(s, SPR_BOSS + ty * 8 + tx * 2);
                set_sprite_prop(s, 3);
                if (sx_ >= -8 && sx_ <= 160)
                    move_sprite(s, (uint8_t)(sx_ + 8),
                                (uint8_t)(boss_y + ty * 16 + 16));
                else move_sprite(s, 0, 0);
                s++;
            }
        }
    } else {
        for (i = 15; i < 23; i++) move_sprite(i, 0, 0);
    }
    /* projeteis 23..28, particulas 29..36 */
    for (i = 0; i < MAX_PROJ; i++) {
        if (pr_on[i]) {
            set_sprite_tile(23 + i, SPR_PROJECTILE);
            set_sprite_prop(23 + i, 4);
            move_sprite(23 + i, (uint8_t)(pr_x[i] - cam_x + 8),
                        (uint8_t)(pr_y[i] + 16));
        } else move_sprite(23 + i, 0, 0);
    }
    for (i = 0; i < MAX_PARTICLES; i++) {
        if (pa_life[i]) {
            pa_life[i]--;
            pa_x[i] += pa_vx[i];
            pa_y[i] += pa_vy[i];
            if ((frame_count & 3) == 0) pa_vy[i]++;
            set_sprite_tile(29 + i, SPR_PARTICLE);
            set_sprite_prop(29 + i, 4);
            move_sprite(29 + i, (uint8_t)(pa_x[i] - cam_x + 8),
                        (uint8_t)(pa_y[i] + 16));
        } else move_sprite(29 + i, 0, 0);
    }
}

/* ---------------- telas ---------------- */
static void show_title(void) {
    uint8_t i;
    game_state = ST_TITLE;
    DISPLAY_OFF;
    hide_all_sprites();
    HIDE_WIN;
    set_bkg_palette(0, 5, (const palette_color_t *)&THEME_PALS[0]);
    clear_screen(4);
    draw_text(3, 2, "NEXUS", 4);
    draw_text(3, 3, "REINO PARTIDO", 4);
    for (i = 0; i < 5; i++) {
        *(uint8_t *)(0x9800 + 5 * 32 + 4 + i * 3) = TILE_FRAGMENT;
        VBK_REG = 1;
        *(uint8_t *)(0x9800 + 5 * 32 + 4 + i * 3) = 3;
        VBK_REG = 0;
    }
    draw_text(2, 7, "JOGO GIGANTESCO", 4);
    draw_text(2, 8, "NO CARTUCHO", 4);
    draw_text(1, 10, "START: NOVO JOGO", 4);
    if (save_exists()) draw_text(1, 11, "A: CONTINUAR SAVE", 4);
    draw_text(1, 13, "SETAS ANDA A PULA", 4);
    draw_text(1, 14, "B ATACA SEL DASH", 4);
    draw_text(1, 15, "CIMA USA BAIXO POC", 4);
    draw_text(1, 16, "A+B NOVA START PAUS", 4);
    DISPLAY_ON;
}
static void start_play(uint8_t from_save) {
    if (from_save && load_game()) {
        /* continua da area salva */
    } else {
        new_game();
    }
    game_state = ST_PLAY;
    SHOW_WIN;
    load_area(area_id, area()->spawnx, area()->spawny);
    save_game();
}
static void show_pause(void) {
    uint8_t i;
    game_state = ST_PAUSE;
    DISPLAY_OFF;
    hide_all_sprites();
    HIDE_WIN;
    clear_screen(4);
    draw_text(6, 1, "PAUSA", 4);
    draw_text(1, 3, "AREA:", 4);
    draw_text(7, 3, AREA_NAMES[area_id], 4);
    draw_text(1, 4, "NIVEL", 4); draw_num(8, 4, player_level, 4);
    draw_text(11, 4, "XP", 4); draw_num(14, 4, player_xp, 4);
    draw_text(1, 5, "VIDA", 4); draw_num(6, 5, player_hp, 4);
    draw_text(10, 5, "/", 4); draw_num(11, 5, player_max_hp, 4);
    draw_text(1, 6, "MOEDAS", 4); draw_num(8, 6, player_coins, 4);
    draw_text(1, 7, "FRAGMENTOS", 4);
    draw_num(12, 7, player_fragments, 4);
    draw_text(14, 7, "/", 4); draw_num(15, 7, RULE_FRAGMENTS_TOTAL, 4);
    draw_text(1, 8, "POCOES", 4); draw_num(8, 8, player_potions, 4);
    draw_text(11, 8, "ABATES", 4); draw_num(18, 8, kills, 4);
    draw_text(1, 10, "MISSOES:", 4);
    for (i = 0; i < N_MISSIONS && i < 6; i++) {
        draw_text(1, 11 + i, mission_done(i) ? "*" : "-", 4);
        draw_text(3, 11 + i, MISSION_NAMES[i], 4);
    }
    draw_text(1, 17, "START VOLTA SELECT", 4);
    DISPLAY_ON;
    save_game();
}
static void show_map(void) {
    uint8_t i;
    game_state = ST_MAP;
    DISPLAY_OFF;
    hide_all_sprites();
    HIDE_WIN;
    clear_screen(4);
    draw_text(7, 1, "MAPA", 4);
    for (i = 0; i < N_AREAS; i++) {
        uint8_t y = 4 + i * 3;
        draw_text(2, y, (visited_mask & (1 << i)) ? AREA_NAMES[i]
                                                  : "??????", 4);
        if (i == area_id) draw_text(0, y, ">", 4);
        if (i + 1 < N_AREAS) draw_text(4, y + 1, "I", 4);
    }
    draw_text(1, 17, "START OU B: VOLTAR", 4);
    DISPLAY_ON;
}
static void show_shop(void) {
    uint8_t i;
    DISPLAY_OFF;
    hide_all_sprites();
    HIDE_WIN;
    clear_screen(4);
    draw_text(4, 1, "LOJA DA VILA", 4);
    draw_text(1, 3, "MOEDAS:", 4);
    draw_num(9, 3, player_coins, 4);
    for (i = 0; i < N_ITEMS; i++) {
        uint8_t y = 5 + i * 2;
        draw_text(0, y, i == shop_cursor ? ">" : " ", 4);
        draw_text(2, y, ITEM_NAMES[i], 4);
        draw_num(2, y + 1, ITEMS[i].price, 4);
        draw_text(6, y + 1, "MOEDAS", 4);
        if (ITEMS[i].effect != 0 && (items_owned & (1 << i)))
            draw_text(13, y + 1, "SEU", 4);
    }
    draw_text(1, 16, "A COMPRA  B SAI", 4);
    DISPLAY_ON;
}
static void shop_buy(void) {
    const ItemDef *it = &ITEMS[shop_cursor];
    if (it->effect != 0 && (items_owned & (1 << shop_cursor))) {
        sfx(1548);
        return;
    }
    if (player_coins < it->price) {
        sfx(1548);
        return;
    }
    player_coins -= it->price;
    purchases++;
    items_owned |= (1 << shop_cursor);
    switch (it->effect) {
        case 0: player_potions += (uint8_t)it->amount; break;
        case 1:
            player_max_hp += it->amount;
            player_hp += it->amount;
            break;
        case 2: max_energy += it->amount; energy = max_energy; break;
        case 3: speed_bonus = 1; break;
        default: magnet_on = 1; break;
    }
    sfx(1881);
    save_game();
    show_shop();
}
static void show_end(void) {
    uint8_t i, done = 0;
    game_state = ST_END;
    end_shown = 1;
    DISPLAY_OFF;
    hide_all_sprites();
    HIDE_WIN;
    clear_screen(4);
    draw_text(3, 2, "REINO RESTAURADO", 4);
    draw_text(1, 4, "O GUARDIAO CAIU E OS", 4);
    draw_text(1, 5, "FRAGMENTOS BRILHAM.", 4);
    for (i = 0; i < N_MISSIONS; i++) if (mission_done(i)) done++;
    draw_text(1, 7, "MISSOES FEITAS:", 4);
    draw_num(17, 7, done, 4);
    draw_text(1, 8, "FRAGMENTOS:", 4);
    draw_num(13, 8, player_fragments, 4);
    draw_text(1, 9, "MOEDAS:", 4); draw_num(9, 9, player_coins, 4);
    draw_text(1, 10, "ABATES:", 4); draw_num(9, 10, kills, 4);
    draw_text(1, 12, "START: CONTINUAR", 4);
    draw_text(1, 13, "EXPLORANDO O REINO", 4);
    DISPLAY_ON;
    save_game();
}
static void resume_play(void) {
    game_state = ST_PLAY;
    SHOW_WIN;
    apply_theme();
    update_camera(1);
    hud_dirty = 1;
}

/* ---------------- principal ---------------- */
void main(void) {
    DISPLAY_OFF;
    set_bkg_data(0, BKG_TILE_COUNT, BKG_TILES);
    set_sprite_data(0, SPR_TILE_COUNT, SPR_TILES);
    set_sprite_palette(0, 6, (const palette_color_t *)SPR_PALS);
    SPRITES_8x16;
    move_win(7, 128);
    audio_init();
    facing = 1;
    new_game();
    show_title();
    SHOW_BKG;
    SHOW_SPRITES;
    DISPLAY_ON;
    if (_cpu == CGB_TYPE) cpu_fast();
    set_interrupts(VBL_IFLAG);
    enable_interrupts();
    while (1) {
        wait_vbl_done();
        if (game_state == ST_PLAY) {
            drain_pending_columns();
            if (hud_dirty) hud_draw();
        }
        frame_count++;
        joy_prev = joy;
        joy = joypad();
        music_update();
        if (msg_timer) {
            msg_timer--;
            if (!msg_timer) hud_dirty = 1;
        }
        switch (game_state) {
            case ST_TITLE:
                if (pressed(J_START)) start_play(0);
                else if (pressed(J_A) && save_exists()) start_play(1);
                break;
            case ST_PLAY:
                if (pressed(J_START)) { show_pause(); break; }
                player_update();
                enemies_update();
                boss_update();
                update_camera(0);
                draw_sprites();
                if (boss_active && (frame_count & 15) == 0) {
                    /* barra do chefao na linha de mensagem */
                    uint8_t i, filled =
                        (uint8_t)((boss_hp * 12UL) / BOSS_HP);
                    for (i = 0; i < 20; i++) msg[i] = ' ';
                    msg[0] = 'C'; msg[1] = 'H'; msg[2] = 'E';
                    msg[3] = 'F'; msg[4] = 'A'; msg[5] = 'O';
                    msg[6] = ' ';
                    for (i = 0; i < 12; i++)
                        msg[7 + i] = i < filled ? '#' : '-';
                    msg[19] = '1' + boss_phase - 1;
                    msg[20] = 0;
                    msg_timer = 20;
                    hud_dirty = 1;
                }
                if (!end_shown && boss_dead &&
                    player_fragments >= MISSIONS[0].goal)
                    show_end();
                break;
            case ST_PAUSE:
                if (pressed(J_START) || pressed(J_B)) resume_play();
                else if (pressed(J_SELECT)) show_map();
                break;
            case ST_MAP:
                if (pressed(J_START) || pressed(J_B)) resume_play();
                break;
            case ST_SHOP:
                if (pressed(J_UP)) {
                    shop_cursor = shop_cursor == 0
                        ? N_ITEMS - 1 : shop_cursor - 1;
                    show_shop();
                } else if (pressed(J_DOWN)) {
                    shop_cursor = (shop_cursor + 1) % N_ITEMS;
                    show_shop();
                } else if (pressed(J_A)) shop_buy();
                else if (pressed(J_B) || pressed(J_START)) resume_play();
                break;
            case ST_END:
                if (pressed(J_START) || pressed(J_A)) resume_play();
                break;
        }
    }
}
