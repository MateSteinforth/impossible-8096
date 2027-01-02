#!/usr/bin/env python3
"""DOOM for the Seiko Instruments Ruputer (MN10200, 102x64 monochrome LCD).
Builds doom.exf from level.py using asm_mn10200.py.
"""
import math
import struct
import level
from asm_mn10200 import MnAsm

# 3x5 pixel font for digits 0-9 and a few HUD chars (each char = 3 columns of 5-bit masks)
FONT_3X5 = {
    '0': (0x1f, 0x11, 0x1f),
    '1': (0x12, 0x1f, 0x10),
    '2': (0x1d, 0x15, 0x17),
    '3': (0x15, 0x15, 0x1f),
    '4': (0x07, 0x04, 0x1f),
    '5': (0x17, 0x15, 0x1d),
    '6': (0x1f, 0x15, 0x1d),
    '7': (0x01, 0x01, 0x1f),
    '8': (0x1f, 0x15, 0x1f),
    '9': (0x17, 0x15, 0x1f),
    'H': (0x1f, 0x04, 0x1f),
    'P': (0x1f, 0x05, 0x07),
    'A': (0x1e, 0x05, 0x1e),
    'M': (0x1f, 0x02, 0x1f),
    'R': (0x1f, 0x0d, 0x16),
    'K': (0x1f, 0x04, 0x1b),
    'W': (0x0f, 0x1c, 0x0f),
    'I': (0x11, 0x1f, 0x11),
    'N': (0x1f, 0x02, 0x1f),
    'D': (0x1f, 0x11, 0x0e),
    'E': (0x1f, 0x15, 0x11),
    'O': (0x0e, 0x11, 0x0e),
    'Y': (0x03, 0x1c, 0x03),
    'L': (0x1f, 0x10, 0x10),
    'T': (0x01, 0x1f, 0x01),
    '-': (0x04, 0x04, 0x04),
    '!': (0x17, 0x00, 0x00),
}

# 8x8 1-bit sprites (8 columns of 8-bit masks, bit 0 = top, bit 7 = bottom)
# Types: 1=IMP, 2=SOL, 3=BOSS, 4=MED, 5=AMM, 6=KEY, 7=ARM, 8=BAR
SPRITES_8X8 = {
    0: (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    1: (0x18, 0x99, 0x7a, 0x3c, 0x3c, 0x7a, 0x99, 0x18),  # IMP (horned, eyes, legs)
    2: (0x00, 0x9c, 0x7a, 0x3e, 0x3e, 0x7a, 0x9c, 0x00),  # SOL (helmeted guard)
    3: (0xe3, 0x7c, 0xfa, 0x7e, 0x7e, 0xfa, 0x7c, 0xe3),  # BOSS (wide horned cyber)
    4: (0x00, 0x7e, 0x42, 0x5a, 0x5a, 0x42, 0x7e, 0x00),  # MED (+)
    5: (0x00, 0x7c, 0x7c, 0x00, 0x7c, 0x7c, 0x00, 0x00),  # AMM (shells)
    6: (0x00, 0x1c, 0x14, 0x1c, 0x08, 0x28, 0x38, 0x00),  # KEY
    7: (0x00, 0x3e, 0x7c, 0x78, 0x78, 0x7c, 0x3e, 0x00),  # ARM
    8: (0x00, 0x7e, 0xdb, 0xdb, 0xdb, 0xdb, 0x7e, 0x00),  # BAR (barrel)
}

# 16-col x 12-row CBM-style perspective double-barrel shotgun (bit 0 = top y=36, bit 11 = bottom y=47)
GUN_COLS = (
    0x0800, 0x0c00, 0x0e00, 0x0fc0, 0x0630, 0x0ffe, 0x0fff, 0x0207,
    0x0207, 0x0fff, 0x0ffe, 0x0630, 0x0fc0, 0x0e00, 0x0c00, 0x0800,
)

# 4x7 bold digits + '%' for CBM-style HUD (bit 0 = top, bit 6 = bottom)
BIG_DIGITS_4X7 = (
    (0x7f, 0x41, 0x41, 0x7f),  # 0
    (0x42, 0x7f, 0x7f, 0x40),  # 1
    (0x79, 0x49, 0x49, 0x4f),  # 2
    (0x49, 0x49, 0x49, 0x7f),  # 3
    (0x0f, 0x08, 0x08, 0x7f),  # 4
    (0x4f, 0x49, 0x49, 0x79),  # 5
    (0x7f, 0x49, 0x49, 0x79),  # 6
    (0x01, 0x01, 0x01, 0x7f),  # 7
    (0x7f, 0x49, 0x49, 0x7f),  # 8
    (0x4f, 0x49, 0x49, 0x7f),  # 9
    (0x43, 0x33, 0x66, 0x61),  # 10 = %
    (0x00, 0x00, 0x00, 0x00),  # 11 = space
)
# 16-col x 8-row muzzle flash (bit 0 = y=30, bit 7 = y=37)
GUN_FLASH = (
    0x00, 0x10, 0x28, 0x54, 0xee, 0x7c, 0xfe, 0x54,
    0x54, 0xfe, 0x7c, 0xee, 0x54, 0x28, 0x10, 0x00,
)

# 8x8 Doomguy faces (8 columns, bit 0 = top)
FACES_8X8 = {
    'norm': (0x7e, 0x81, 0xa5, 0xc9, 0xc9, 0xa5, 0x81, 0x7e),
    'hurt': (0x7e, 0x81, 0x95, 0xd5, 0xd5, 0x95, 0x81, 0x7e),
    'dead': (0x7e, 0xa5, 0x99, 0xa5, 0xa5, 0x99, 0xa5, 0x7e),
}


def build():
    vs, W = level.build()
    S = level.S
    THINGS = level.THINGS

    a = MnAsm(org=0x040000)

    # ================================================================
    # ENTRY POINT
    # ================================================================
    a.label('start')
    a.jsr('init_game')

    a.label('main_loop')
    a.jsr('update_input')
    a.jsr('update_doors')
    a.jsr('update_enemies')
    a.jsr('clear_fb')

    # Check automap flag
    a.mov_ld_abs24('v_automap', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bne('do_map')
    a.jsr('render_3d')
    a.bra('after_view')
    a.label('do_map')
    a.jsr('render_map')
    a.label('after_view')

    a.jsr('draw_hud')
    a.jsr('lcd_blit')

    # Increment tick
    a.mov_ld_abs24('v_tick', 'd0')
    a.add_imm8_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_tick')
    a.jmp('main_loop')

    # ================================================================
    # INIT GAME
    # ================================================================
    a.label('init_game')
    # Player start: (38, 122) -> 8.8 fixed point
    a.mov_imm16_d(38 * 256, 'd0')
    a.mov_st_abs24('d0', 'v_px')
    a.mov_imm16_d(122 * 256, 'd0')
    a.mov_st_abs24('d0', 'v_py')
    a.mov_imm16_d(0, 'd0')
    a.mov_st_abs24('d0', 'v_pa')
    start_sec = level.where(38, 122)
    a.mov_imm16_d(start_sec, 'd0')
    a.mov_st_abs24('d0', 'v_psec')
    a.mov_imm16_d(S[start_sec]['f'] + 36, 'd0')
    a.mov_st_abs24('d0', 'v_pz')

    a.mov_imm16_d(100, 'd0')
    a.mov_st_abs24('d0', 'v_hp')
    a.mov_imm16_d(50, 'd0')
    a.mov_st_abs24('d0', 'v_ammo')
    a.mov_imm16_d(0, 'd0')
    a.mov_st_abs24('d0', 'v_armor')
    a.mov_st_abs24('d0', 'v_haskey')
    a.mov_st_abs24('d0', 'v_fire_t')
    a.mov_st_abs24('d0', 'v_hurt_t')
    a.mov_st_abs24('d0', 'v_automap')
    a.mov_st_abs24('d0', 'v_gameover')
    a.mov_st_abs24('d0', 'v_won')
    a.mov_imm16_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_tick')

    # Zero vertex transform cache stamps
    a.mov_imm24_a('v_vx_stamp', 'a0')
    a.mov_imm16_d(0, 'd0')
    a.mov_imm16_d(len(vs) * 2, 'd1')
    a.mov_imm16_d(0, 'd2')
    a.label('init_vx_lp')
    a.mov_st_idx('d0', 'd2', 'a0')
    a.add_imm8_d(2, 'd2')
    a.cmp_dd('d1', 'd2')
    a.blt('init_vx_lp')

    # Copy initial sector floor/ceiling heights into RAM
    a.mov_imm24_a('t_sec_f', 'a0')
    a.mov_imm24_a('v_sec_f', 'a1')
    a.mov_imm16_d(len(S) * 2, 'd1')
    a.mov_imm16_d(0, 'd2')
    a.label('init_sec_lp')
    a.mov_ld_idx('d2', 'a0', 'd0')
    a.mov_st_idx('d0', 'd2', 'a1')
    a.add_imm8_d(2, 'd2')
    a.cmp_dd('d1', 'd2')
    a.blt('init_sec_lp')

    a.mov_imm24_a('t_sec_c', 'a0')
    a.mov_imm24_a('v_sec_c', 'a1')
    a.mov_imm16_d(0, 'd2')
    a.label('init_secc_lp')
    a.mov_ld_idx('d2', 'a0', 'd0')
    a.mov_st_idx('d0', 'd2', 'a1')
    a.add_imm8_d(2, 'd2')
    a.cmp_dd('d1', 'd2')
    a.blt('init_secc_lp')

    # Zero door states
    a.mov_imm24_a('v_door_st', 'a0')
    a.mov_imm16_d(0, 'd0')
    a.mov_imm16_d(0, 'd2')
    a.label('init_door_lp')
    a.mov_st_idx('d0', 'd2', 'a0')
    a.add_imm8_d(2, 'd2')
    a.cmp_dd('d1', 'd2')
    a.blt('init_door_lp')

    # Copy things table to RAM (16 bytes per thing)
    a.mov_imm24_a('t_things_init', 'a0')
    a.mov_imm24_a('v_things', 'a1')
    a.mov_imm16_d(len(THINGS) * 16, 'd1')
    a.mov_imm16_d(0, 'd2')
    a.label('init_th_lp')
    a.mov_ld_idx('d2', 'a0', 'd0')
    a.mov_st_idx('d0', 'd2', 'a1')
    a.add_imm8_d(2, 'd2')
    a.cmp_dd('d1', 'd2')
    a.blt('init_th_lp')

    a.rts()

    # ================================================================
    # CLEAR FRAMEBUFFER (816 bytes = 408 words = 51 * 8 words)
    # ================================================================
    a.label('clear_fb')
    a.mov_imm24_a('v_fb', 'a0')
    a.mov_imm16_d(0, 'd0')
    a.mov_imm16_d(51, 'd1')
    a.label('clr_lp')
    for _ in range(8):
        a.mov_st_ind('d0', 'a0')
        a.add_imm8_a(2, 'a0')
    a.add_imm8_d(-1, 'd1')
    a.bne('clr_lp')
    a.rts()

    # ================================================================
    # LCD BLIT: 8 pages x 102 bytes -> ports 0x10 (ctrl) and 0x14 (data)
    # ================================================================
    a.label('lcd_blit')
    a.mov_imm24_a('v_fb', 'a0')
    a.mov_imm16_d(0, 'd2')  # page = 0..7
    a.label('blit_page')
    # Set page: 0xb0 | page -> 0x10
    a.mov_dd('d2', 'd0')
    a.or_imm16_d(0xb0, 'd0')
    a.movb_st_abs16('d0', 0x10)
    # Set col high = 0 (0x14 in Aurex2 because data -= 4)
    a.mov_imm16_d(0x14, 'd0')
    a.movb_st_abs16('d0', 0x10)
    # Set col low = 0
    a.mov_imm16_d(0x00, 'd0')
    a.movb_st_abs16('d0', 0x10)

    a.mov_imm16_d(17, 'd1')
    a.label('blit_col')
    for _ in range(6):
        a.movbu_ld_ind('a0', 'd0')
        a.movb_st_abs16('d0', 0x14)
        a.add_imm8_a(1, 'a0')
    a.add_imm8_d(-1, 'd1')
    a.bne('blit_col')

    a.add_imm8_d(1, 'd2')
    a.cmp_imm8_d(8, 'd2')
    a.blt('blit_page')
    a.rts()

    # ================================================================
    # VLINE: draw vertical span [y0, y1) at column x with 8-bit pattern
    # Inputs (in RAM args to keep registers clean):
    #   v_arg_x (0..101), v_arg_y0, v_arg_y1, v_arg_pat (0..255)
    # ================================================================
    a.label('vline')
    a.mov_ld_abs24('v_arg_y0', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bge('vl_y0_ok')
    a.mov_imm16_d(0, 'd0')
    a.label('vl_y0_ok')
    a.mov_ld_abs24('v_arg_y1', 'd1')
    a.cmp_imm8_d(48, 'd1')
    a.ble('vl_y1_ok')
    a.mov_imm16_d(48, 'd1')
    a.label('vl_y1_ok')
    a.cmp_dd('d1', 'd0')  # y0 - y1
    a.blt('vl_go')
    a.rts()

    a.label('vl_go')
    # d0 = y0, d1 = y1
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.mov_st_abs24('d1', 'v_arg_y1')

    # p0 = y0 >> 3, p1 = (y1 - 1) >> 3
    a.mov_dd('d0', 'd2')
    a.lsr('d2'); a.lsr('d2'); a.lsr('d2')  # d2 = p0
    a.mov_dd('d1', 'd3')
    a.add_imm8_d(-1, 'd3')
    a.lsr('d3'); a.lsr('d3'); a.lsr('d3')  # d3 = p1
    a.mov_st_abs24('d3', 'v_vl_p1')

    a.mov_imm24_a('v_fb', 'a0')
    a.mov_ld_abs24('v_arg_x', 'd0')
    a.add_da('d0', 'a0')  # a0 = v_fb + x
    a.mov_dd('d2', 'd1')
    a.mov_imm16_d(102, 'd3')
    a.mul('d3', 'd1')
    a.add_da('d1', 'a0')  # a0 = v_fb + x + p0 * 102

    # First iteration is p == p0; track p0 in v_vl_off (or just compare)
    a.mov_st_abs24('d2', 'v_vl_off')

    # d2 = current page p
    a.label('vl_page_lp')
    a.mov_imm16_d(0xff, 'd0')  # d0 = mask

    # if p == p0: mask &= (0xff << (y0 & 7))
    a.mov_ld_abs24('v_vl_off', 'd3')
    a.cmp_dd('d2', 'd3')
    a.bne('vl_not_p0')
    a.mov_ld_abs24('v_arg_y0', 'd1')
    a.and_imm16_d(7, 'd1')
    a.mov_imm24_a('t_top_mask', 'a1')
    a.movbu_ld_idx('d1', 'a1', 'd3')
    a.and_dd('d3', 'd0')
    a.label('vl_not_p0')

    # if p == p1: mask &= bot_mask[(y1 - 1) & 7]
    a.mov_ld_abs24('v_vl_p1', 'd3')
    a.cmp_dd('d2', 'd3')
    a.bne('vl_not_p1')
    a.mov_ld_abs24('v_arg_y1', 'd1')
    a.add_imm8_d(-1, 'd1')
    a.and_imm16_d(7, 'd1')
    a.mov_imm24_a('t_bot_mask', 'a1')
    a.movbu_ld_idx('d1', 'a1', 'd3')
    a.and_dd('d3', 'd0')
    a.label('vl_not_p1')

    a.movbu_ld_ind('a0', 'd3')  # old = fb[p*102 + x]
    a.mov_dd('d0', 'd1')
    a.not_d('d1')
    a.and_dd('d1', 'd3')  # d3 = old & ~mask
    a.mov_ld_abs24('v_arg_pat', 'd1')
    a.and_dd('d1', 'd0')  # d0 = pat & mask
    a.or_dd('d0', 'd3')   # d3 = new byte
    a.movb_st_ind('d3', 'a0')
    a.add_imm8_a(102, 'a0')

    a.add_imm8_d(1, 'd2')
    a.mov_ld_abs24('v_vl_p1', 'd3')
    a.cmp_dd('d3', 'd2')
    a.ble('vl_page_lp')
    a.rts()

    # ================================================================
    # SET_PX: sets 1 pixel at (v_arg_x, v_arg_y0) in 0..101 x 0..47
    # Clobbers d0, d1, d2, a0, a1
    # ================================================================
    a.label('set_px')
    a.mov_ld_abs24('v_arg_y0', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.blt('spx_ret')
    a.cmp_imm8_d(48, 'd0')
    a.bge('spx_ret')
    a.mov_ld_abs24('v_arg_x', 'd1')
    a.cmp_imm8_d(0, 'd1')
    a.blt('spx_ret')
    a.cmp_imm8_d(102, 'd1')
    a.bge('spx_ret')
    a.bra('spx_go')

    a.label('set_px_inbounds')
    a.mov_ld_abs24('v_arg_x', 'd1')
    a.label('spx_go')
    a.mov_dd('d0', 'd2')
    a.add_dd('d2', 'd2')  # y * 2
    a.mov_imm24_a('t_row_off', 'a1')
    a.mov_ld_idx('d2', 'a1', 'd2')  # (y >> 3) * 102
    a.add_dd('d1', 'd2')  # + x
    a.mov_imm24_a('v_fb', 'a0')
    a.add_da('d2', 'a0')
    a.mov_imm24_a('t_row_bit', 'a1')
    a.movbu_ld_idx('d0', 'a1', 'd0')
    a.movbu_ld_ind('a0', 'd1')
    a.or_dd('d0', 'd1')
    a.movb_st_ind('d1', 'a0')
    a.label('spx_ret')
    a.rts()

    # ================================================================
    # UPDATE INPUT (read 0x51 ONCE per frame!)
    # Bits: 0=A, 1=D(map), 2=C(use/strafe), 3=B(fire), 4=L, 5=U, 6=R, 7=D
    # ================================================================
    a.label('update_input')
    a.movbu_ld_abs16(0x51, 'd0')
    a.mov_st_abs24('d0', 'v_keys')

    # If gameover or won: press A(0x01) or B(0x08) to restart
    a.mov_ld_abs24('v_gameover', 'd1')
    a.mov_ld_abs24('v_won', 'd2')
    a.or_dd('d2', 'd1')
    a.cmp_imm8_d(0, 'd1')
    a.beq('inp_alive')
    a.and_imm16_d(0x09, 'd0')
    a.beq('inp_done')
    a.jsr('init_game')
    a.label('inp_done')
    a.rts()

    a.label('inp_alive')
    # Toggle automap on D (0x02) edge
    a.mov_ld_abs24('v_prev_keys', 'd1')
    a.mov_st_abs24('d0', 'v_prev_keys')
    a.not_d('d1')
    a.and_dd('d0', 'd1')  # newly pressed bits in d1
    a.mov_st_abs24('d1', 'v_new_keys')

    a.mov_dd('d1', 'd2')
    a.and_imm16_d(0x02, 'd2')
    a.beq('inp_no_map')
    a.mov_ld_abs24('v_automap', 'd2')
    a.xor_imm16_d(1, 'd2')
    a.mov_st_abs24('d2', 'v_automap')
    a.label('inp_no_map')

    # Turn Left (0x10) / Right (0x40) unless C (0x04) is held (strafe)
    a.mov_ld_abs24('v_keys', 'd0')
    a.mov_dd('d0', 'd1')
    a.and_imm16_d(0x04, 'd1')
    a.bne('inp_strafe')

    a.mov_dd('d0', 'd1')
    a.and_imm16_d(0x10, 'd1')
    a.beq('inp_no_left')
    a.mov_ld_abs24('v_pa', 'd2')
    a.add_imm8_d(-4, 'd2')
    a.and_imm16_d(0xff, 'd2')
    a.mov_st_abs24('d2', 'v_pa')
    a.label('inp_no_left')

    a.mov_ld_abs24('v_keys', 'd0')
    a.and_imm16_d(0x40, 'd0')
    a.beq('inp_move_fb')
    a.mov_ld_abs24('v_pa', 'd2')
    a.add_imm8_d(4, 'd2')
    a.and_imm16_d(0xff, 'd2')
    a.mov_st_abs24('d2', 'v_pa')
    a.bra('inp_move_fb')

    a.label('inp_strafe')
    # Strafe left/right: angle +/- 64
    a.mov_ld_abs24('v_keys', 'd0')
    a.and_imm16_d(0x10, 'd0')
    a.beq('inp_no_sl')
    a.mov_ld_abs24('v_pa', 'd0')
    a.add_imm8_d(-64, 'd0')
    a.and_imm16_d(0xff, 'd0')
    a.jsr('try_move_dir')
    a.label('inp_no_sl')
    a.mov_ld_abs24('v_keys', 'd0')
    a.and_imm16_d(0x40, 'd0')
    a.beq('inp_move_fb')
    a.mov_ld_abs24('v_pa', 'd0')
    a.add_imm8_d(64, 'd0')
    a.and_imm16_d(0xff, 'd0')
    a.jsr('try_move_dir')

    a.label('inp_move_fb')
    # Up (0x20) -> move in pa; Down (0x80) -> move in pa + 128
    a.mov_ld_abs24('v_keys', 'd0')
    a.and_imm16_d(0x20, 'd0')
    a.beq('inp_no_up')
    a.mov_ld_abs24('v_pa', 'd0')
    a.jsr('try_move_dir')
    a.label('inp_no_up')

    a.mov_ld_abs24('v_keys', 'd0')
    a.and_imm16_d(0x80, 'd0')
    a.beq('inp_no_dn')
    a.mov_ld_abs24('v_pa', 'd0')
    a.add_imm8_d(128, 'd0')
    a.and_imm16_d(0xff, 'd0')
    a.jsr('try_move_dir')
    a.label('inp_no_dn')

    # Use / Open door on C (0x04) newly pressed OR automatically when bumping a door!
    a.mov_ld_abs24('v_new_keys', 'd0')
    a.and_imm16_d(0x04, 'd0')
    a.beq('inp_no_use')
    a.jsr('try_use')
    a.label('inp_no_use')

    # Fire on B (0x08) newly pressed (or when fire_t == 0 and B held)
    a.mov_ld_abs24('v_fire_t', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.beq('inp_chk_fire')
    a.add_imm8_d(-1, 'd0')
    a.mov_st_abs24('d0', 'v_fire_t')
    a.bra('inp_after_fire')
    a.label('inp_chk_fire')
    a.mov_ld_abs24('v_keys', 'd0')
    a.and_imm16_d(0x08, 'd0')
    a.beq('inp_after_fire')
    a.jsr('fire_weapon')
    a.label('inp_after_fire')

    # Check pickups & nuke floor
    a.jsr('check_pickups')
    a.rts()

    # ================================================================
    # TRY_MOVE_DIR: d0 = angle (0..255). Moves player by ~0.55 units
    # Checks sector walls & closed doors, updates v_px, v_py, v_psec, v_pz
    # ================================================================
    a.label('try_move_dir')
    a.add_dd('d0', 'd0')  # *2 for int16 table
    a.mov_imm24_a('t_cos', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')  # d1 = cos(a) * 256
    a.mov_imm24_a('t_sin', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')  # d2 = sin(a) * 256

    # Step = 0.625 units -> (cos * 160) >> 8 = ~160 in 8.8
    # Actually: cos is in [-256..256]. (cos >> 1) gives [-128..128] = 0.5 units in 8.8!
    a.asr('d1')
    a.asr('d2')
    a.mov_ld_abs24('v_px', 'd0')
    a.add_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_nx')
    a.mov_ld_abs24('v_py', 'd0')
    a.add_dd('d2', 'd0')
    a.mov_st_abs24('d0', 'v_ny')

    # Find which sector (nx, ny) is in, or test walls of current sector
    # First check if (nx, ny) is inside current sector or any neighbor portal!
    a.mov_ld_abs24('v_psec', 'd0')
    a.jsr('point_in_sec')
    a.cmp_imm8_d(0, 'd0')
    a.beq('tm_chk_portals')
    # Still in current sector!
    a.mov_ld_abs24('v_nx', 'd0')
    a.mov_st_abs24('d0', 'v_px')
    a.mov_ld_abs24('v_ny', 'd0')
    a.mov_st_abs24('d0', 'v_py')
    a.rts()

    a.label('tm_chk_portals')
    # Loop over walls of v_psec
    a.mov_ld_abs24('v_psec', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_sec_w0', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')  # w0
    a.mov_imm24_a('t_sec_w1', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')  # w1
    a.mov_st_abs24('d2', 'v_tm_w1')

    a.label('tm_w_lp')
    a.mov_ld_abs24('v_tm_w1', 'd2')
    a.cmp_dd('d2', 'd1')
    a.bge('tm_blocked')

    a.mov_dd('d1', 'd0')
    a.add_dd('d0', 'd0')  # *2
    a.mov_imm24_a('t_wall_nb', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd3')  # neighbor sector or 255
    a.cmp_imm16_d(255, 'd3')
    a.beq('tm_w_next')

    # Check if neighbor has headroom (sec_c[nb] - sec_f[nb] >= 24)
    # and step height (sec_f[nb] - sec_f[psec] <= 20)
    a.mov_dd('d3', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('v_sec_c', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')  # nb_c
    a.mov_imm24_a('v_sec_f', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd0')  # nb_f
    a.sub_dd('d0', 'd2')  # d2 = nb_c - nb_f
    a.cmp_imm8_d(24, 'd2')
    a.blt('tm_maybe_door')

    # Check if (nx, ny) is inside nb
    a.mov_st_abs24('d1', 'v_tm_wi')
    a.mov_st_abs24('d3', 'v_tm_nb')
    a.mov_dd('d3', 'd0')
    a.jsr('point_in_sec')
    a.cmp_imm8_d(0, 'd0')
    a.beq('tm_w_next_r')

    # Move into neighbor sector!
    a.mov_ld_abs24('v_nx', 'd0')
    a.mov_st_abs24('d0', 'v_px')
    a.mov_ld_abs24('v_ny', 'd0')
    a.mov_st_abs24('d0', 'v_py')
    a.mov_ld_abs24('v_tm_nb', 'd0')
    a.mov_st_abs24('d0', 'v_psec')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('v_sec_f', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd0')
    a.add_imm8_d(36, 'd0')
    a.mov_st_abs24('d0', 'v_pz')
    a.rts()

    a.label('tm_maybe_door')
    # Auto-open unlocked door when bumping into it!
    a.mov_st_abs24('d1', 'v_tm_wi')
    a.mov_dd('d3', 'd0')
    a.jsr('try_open_sec')
    a.mov_ld_abs24('v_tm_wi', 'd1')
    a.bra('tm_w_next')

    a.label('tm_w_next_r')
    a.mov_ld_abs24('v_tm_wi', 'd1')
    a.label('tm_w_next')
    a.add_imm8_d(1, 'd1')
    a.jmp('tm_w_lp')

    a.label('tm_blocked')
    a.rts()

    # ================================================================
    # POINT_IN_SEC: d0 = sector index. Uses v_nx, v_ny (8.8).
    # Returns d0 = 1 if inside (with small margin), 0 if outside.
    # ================================================================
    a.label('point_in_sec')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_sec_w0', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')  # w0
    a.mov_imm24_a('t_sec_w1', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')  # w1
    a.mov_st_abs24('d2', 'v_pis_w1')

    # Convert v_nx, v_ny to 1/16 units (>> 4)
    a.mov_ld_abs24('v_nx', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_pis_x')
    a.mov_ld_abs24('v_ny', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_pis_y')

    a.label('pis_lp')
    a.mov_ld_abs24('v_pis_w1', 'd2')
    a.cmp_dd('d2', 'd1')
    a.blt('pis_chk_edge')
    a.jmp('pis_yes')
    a.label('pis_chk_edge')

    a.mov_dd('d1', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_wall_a', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')  # va * 2
    a.mov_imm24_a('t_wall_b', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd3')  # vb * 2

    a.mov_imm24_a('t_vx', 'a0')
    a.mov_ld_idx('d2', 'a0', 'd0')  # ax
    a.mov_ld_idx('d3', 'a0', 'd2')  # bx
    a.mov_st_abs24('d0', 'v_pis_ax')

    # cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    a.sub_dd('d0', 'd2')  # d2 = bx - ax
    # Reload va*2 to get ay
    a.mov_dd('d1', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_wall_a', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd3')  # va*2
    a.mov_imm24_a('t_vy', 'a0')
    a.mov_ld_idx('d3', 'a0', 'd3')  # ay
    a.mov_st_abs24('d3', 'v_pis_ay')

    a.mov_ld_abs24('v_pis_y', 'd0')
    a.sub_dd('d3', 'd0')  # d0 = py - ay
    a.mul('d2', 'd0')     # (MDR:d0) = (bx - ax) * (py - ay)
    a.mov_st_abs24('d0', 'v_pis_p1l')
    a.mov_mdr_d('d0')
    a.mov_st_abs24('d0', 'v_pis_p1h')

    # Now compute (by - ay) * (px - ax)
    a.mov_dd('d1', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_wall_b', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd3')  # vb*2
    a.mov_imm24_a('t_vy', 'a0')
    a.mov_ld_idx('d3', 'a0', 'd2')  # by
    a.mov_ld_abs24('v_pis_ay', 'd3')
    a.sub_dd('d3', 'd2')  # d2 = by - ay

    a.mov_ld_abs24('v_pis_x', 'd0')
    a.mov_ld_abs24('v_pis_ax', 'd3')
    a.sub_dd('d3', 'd0')  # d0 = px - ax
    a.mul('d2', 'd0')     # (MDR:d0) = (by - ay) * (px - ax)
    a.mov_mdr_d('d2')     # d2 = p2h, d0 = p2l

    # Compare 32-bit signed: p1 - p2 > 0
    a.mov_ld_abs24('v_pis_p1h', 'd3')
    a.cmp_dd('d2', 'd3')  # p1h - p2h
    a.blt('pis_no')
    a.bgt('pis_ok')
    # Equal high words: compare unsigned low words
    a.mov_ld_abs24('v_pis_p1l', 'd3')
    a.cmp_dd('d0', 'd3')
    a.bls('pis_no')

    a.label('pis_ok')
    a.add_imm8_d(1, 'd1')
    a.jmp('pis_lp')

    a.label('pis_no')
    a.mov_imm16_d(0, 'd0')
    a.rts()

    a.label('pis_yes')
    a.mov_imm16_d(1, 'd0')
    a.rts()

    # ================================================================
    # TRY_OPEN_SEC: d0 = sector index
    # ================================================================
    a.label('try_open_sec')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_sec_k', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')  # kind
    # DOORK=1, LOCKED=2, SECRET=5
    a.cmp_imm8_d(1, 'd1')
    a.beq('tos_open')
    a.cmp_imm8_d(5, 'd1')
    a.beq('tos_open')
    a.cmp_imm8_d(2, 'd1')
    a.bne('tos_ret')
    # Locked: need key
    a.mov_ld_abs24('v_haskey', 'd2')
    a.cmp_imm8_d(0, 'd2')
    a.beq('tos_ret')
    a.label('tos_open')
    a.mov_imm24_a('v_door_st', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')
    a.cmp_imm8_d(0, 'd2')
    a.bne('tos_ret')
    a.mov_imm16_d(1, 'd2')
    a.mov_st_idx('d2', 'd0', 'a0')
    a.label('tos_ret')
    a.rts()

    # ================================================================
    # TRY_USE: open adjacent door or activate exit switch
    # ================================================================
    a.label('try_use')
    a.mov_ld_abs24('v_psec', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_sec_k', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.cmp_imm8_d(4, 'd1')  # EXIT sector!
    a.bne('tu_doors')
    a.mov_imm16_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_won')
    a.rts()

    a.label('tu_doors')
    a.mov_imm24_a('t_sec_w0', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_imm24_a('t_sec_w1', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')
    a.label('tu_lp')
    a.cmp_dd('d2', 'd1')
    a.bge('tu_done')
    a.mov_dd('d1', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_wall_nb', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd0')
    a.cmp_imm16_d(255, 'd0')
    a.beq('tu_next')
    a.mov_st_abs24('d1', 'v_tmp1')
    a.mov_st_abs24('d2', 'v_tmp2')
    a.jsr('try_open_sec')
    a.mov_ld_abs24('v_tmp1', 'd1')
    a.mov_ld_abs24('v_tmp2', 'd2')
    a.label('tu_next')
    a.add_imm8_d(1, 'd1')
    a.bra('tu_lp')
    a.label('tu_done')
    a.rts()

    # ================================================================
    # UPDATE_DOORS: animate opening doors (raise ceiling to floor + 88)
    # ================================================================
    a.label('update_doors')
    a.mov_imm16_d(0, 'd1')
    a.label('ud_lp')
    a.mov_dd('d1', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('v_door_st', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')
    a.cmp_imm8_d(1, 'd2')
    a.bne('ud_next')
    a.mov_imm24_a('v_sec_c', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd3')
    a.add_imm8_d(8, 'd3')
    a.mov_st_idx('d3', 'd0', 'a0')
    a.mov_imm24_a('v_sec_f', 'a1')
    a.mov_ld_idx('d0', 'a1', 'd2')
    a.add_imm8_d(88, 'd2')
    a.cmp_dd('d2', 'd3')
    a.blt('ud_next')
    a.mov_imm24_a('v_door_st', 'a0')
    a.mov_imm16_d(2, 'd2')
    a.mov_st_idx('d2', 'd0', 'a0')
    a.label('ud_next')
    a.add_imm8_d(1, 'd1')
    a.cmp_imm8_d(len(S), 'd1')
    a.blt('ud_lp')
    a.rts()

    # ================================================================
    # FIRE_WEAPON: decrement ammo, hitscan center column against active things
    # ================================================================
    a.label('fire_weapon')
    a.mov_ld_abs24('v_ammo', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bne('fw_has_ammo')
    a.rts()
    a.label('fw_has_ammo')
    a.add_imm8_d(-1, 'd0')
    a.mov_st_abs24('d0', 'v_ammo')
    a.mov_imm16_d(5, 'd0')
    a.mov_st_abs24('d0', 'v_fire_t')

    # Check things near center aim (|tx| < tz/3 + 12, tz > 0)
    a.mov_ld_abs24('v_pa', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_cos', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_st_abs24('d1', 'v_cam_cos')
    a.mov_imm24_a('t_sin', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_st_abs24('d1', 'v_cam_sin')

    a.mov_ld_abs24('v_px', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_cam_px')
    a.mov_ld_abs24('v_py', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_cam_py')

    a.mov_imm16_d(0, 'd0')
    a.mov_st_abs24('d0', 'v_ds_ptr')
    a.mov_imm16_d(len(THINGS), 'd0')
    a.mov_st_abs24('d0', 'v_ds_cnt')

    a.label('fw_lp')
    a.mov_ld_abs24('v_ds_cnt', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bgt('fw_go')
    a.rts()
    a.label('fw_go')
    a.add_imm8_d(-1, 'd0')
    a.mov_st_abs24('d0', 'v_ds_cnt')

    a.mov_imm24_a('v_things', 'a0')
    a.mov_ld_abs24('v_ds_ptr', 'd0')
    a.add_da('d0', 'a0')
    a.mov_ld_d8(8, 'a0', 'd0')  # hp
    a.cmp_imm8_d(0, 'd0')
    a.ble('fw_next')
    a.mov_ld_d8(6, 'a0', 'd0')  # type: 1..3 = monsters, 8 = barrel
    a.cmp_imm8_d(4, 'd0')
    a.blt('fw_target')
    a.cmp_imm8_d(8, 'd0')
    a.bne('fw_next')
    a.label('fw_target')

    a.mov_ld_d8(0, 'a0', 'd0')
    a.mov_ld_d8(2, 'a0', 'd3')
    a.jsr('xform_pt')  # d0 = tx, d1 = tz
    a.cmp_imm8_d(8, 'd1')
    a.blt('fw_next')
    a.cmp_imm16_d(240, 'd1')
    a.bgt('fw_next')

    # |tx| < tz/4 + 8
    a.cmp_imm8_d(0, 'd0')
    a.bge('fw_tx_pos')
    a.not_d('d0')
    a.add_imm8_d(1, 'd0')
    a.label('fw_tx_pos')
    a.asr('d1'); a.asr('d1')
    a.add_imm8_d(8, 'd1')
    a.cmp_dd('d1', 'd0')
    a.bgt('fw_next')

    # Hit! Deal 25 damage
    a.mov_imm24_a('v_things', 'a0')
    a.mov_ld_abs24('v_ds_ptr', 'd0')
    a.add_da('d0', 'a0')
    a.mov_ld_d8(8, 'a0', 'd0')
    a.add_imm8_d(-25, 'd0')
    a.mov_st_d8('d0', 8, 'a0')
    a.rts()

    a.label('fw_next')
    a.mov_ld_abs24('v_ds_ptr', 'd0')
    a.add_imm8_d(16, 'd0')
    a.mov_st_abs24('d0', 'v_ds_ptr')
    a.jmp('fw_lp')

    # ================================================================
    # CHECK_PICKUPS & NUKE DAMAGE
    # ================================================================
    a.label('check_pickups')
    a.mov_ld_abs24('v_px', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_tdx')
    a.mov_ld_abs24('v_py', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_tdy')

    a.mov_imm24_a('v_things', 'a2')
    a.mov_imm16_d(len(THINGS), 'd3')
    a.label('cp_lp')
    a.mov_ld_d8(8, 'a2', 'd0')  # hp > 0 means active
    a.cmp_imm8_d(0, 'd0')
    a.ble('cp_next')
    a.mov_ld_d8(6, 'a2', 'd0')  # type 4..7 = pickups
    a.cmp_imm8_d(4, 'd0')
    a.blt('cp_next')
    a.cmp_imm8_d(7, 'd0')
    a.bgt('cp_next')

    # |x - px| + |y - py| < 32 (2 units)
    a.mov_ld_d8(0, 'a2', 'd1')
    a.mov_ld_abs24('v_tdx', 'd2')
    a.sub_dd('d2', 'd1')
    a.bge('cp_dxp')
    a.not_d('d1'); a.add_imm8_d(1, 'd1')
    a.label('cp_dxp')
    a.cmp_imm8_d(28, 'd1')
    a.bgt('cp_next')

    a.mov_ld_d8(2, 'a2', 'd1')
    a.mov_ld_abs24('v_tdy', 'd2')
    a.sub_dd('d2', 'd1')
    a.bge('cp_dyp')
    a.not_d('d1'); a.add_imm8_d(1, 'd1')
    a.label('cp_dyp')
    a.cmp_imm8_d(28, 'd1')
    a.bgt('cp_next')

    # Collect!
    a.mov_imm16_d(0, 'd1')
    a.mov_st_d8('d1', 8, 'a2')
    a.cmp_imm8_d(4, 'd0')  # MED
    a.bne('cp_n4')
    a.mov_ld_abs24('v_hp', 'd1')
    a.add_imm8_d(25, 'd1')
    a.cmp_imm8_d(100, 'd1')
    a.ble('cp_hpok')
    a.mov_imm16_d(100, 'd1')
    a.label('cp_hpok')
    a.mov_st_abs24('d1', 'v_hp')
    a.bra('cp_next')
    a.label('cp_n4')
    a.cmp_imm8_d(5, 'd0')  # AMM
    a.bne('cp_n5')
    a.mov_ld_abs24('v_ammo', 'd1')
    a.add_imm8_d(15, 'd1')
    a.mov_st_abs24('d1', 'v_ammo')
    a.bra('cp_next')
    a.label('cp_n5')
    a.cmp_imm8_d(6, 'd0')  # KEY
    a.bne('cp_n6')
    a.mov_imm16_d(1, 'd1')
    a.mov_st_abs24('d1', 'v_haskey')
    a.bra('cp_next')
    a.label('cp_n6')
    # ARM
    a.mov_imm16_d(50, 'd1')
    a.mov_st_abs24('d1', 'v_armor')

    a.label('cp_next')
    a.add_imm8_a(16, 'a2')
    a.add_imm8_d(-1, 'd3')
    a.bne('cp_lp')
    a.rts()

    # ================================================================
    # UPDATE_ENEMIES: simple chase & periodic damage when close
    # ================================================================
    a.label('update_enemies')
    a.mov_ld_abs24('v_tick', 'd0')
    a.and_imm16_d(3, 'd0')
    a.beq('ue_go')
    a.rts()
    a.label('ue_go')
    a.mov_ld_abs24('v_px', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_tdx')
    a.mov_ld_abs24('v_py', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_tdy')

    a.mov_imm24_a('v_things', 'a2')
    a.mov_imm16_d(len(THINGS), 'd3')
    a.label('ue_lp')
    a.mov_ld_d8(8, 'a2', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.ble('ue_next')
    a.mov_ld_d8(6, 'a2', 'd0')
    a.cmp_imm8_d(4, 'd0')
    a.bge('ue_next')

    # Distance |dx| + |dy|
    a.mov_ld_d8(0, 'a2', 'd1')
    a.mov_ld_abs24('v_tdx', 'd2')
    a.sub_dd('d1', 'd2')  # px - tx
    a.mov_dd('d2', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bge('ue_axp')
    a.not_d('d0'); a.add_imm8_d(1, 'd0')
    a.label('ue_axp')
    a.cmp_imm16_d(320, 'd0')  # awake within 20 units
    a.bgt('ue_next')

    # Step toward player by 2 (1/8 unit)
    a.cmp_imm8_d(0, 'd2')
    a.beq('ue_y')
    a.blt('ue_xm')
    a.add_imm8_d(2, 'd1')
    a.bra('ue_xs')
    a.label('ue_xm')
    a.add_imm8_d(-2, 'd1')
    a.label('ue_xs')
    a.mov_st_d8('d1', 0, 'a2')

    a.label('ue_y')
    a.mov_ld_d8(2, 'a2', 'd1')
    a.mov_ld_abs24('v_tdy', 'd2')
    a.sub_dd('d1', 'd2')
    a.cmp_imm8_d(0, 'd2')
    a.beq('ue_atk')
    a.blt('ue_ym')
    a.add_imm8_d(2, 'd1')
    a.bra('ue_ys')
    a.label('ue_ym')
    a.add_imm8_d(-2, 'd1')
    a.label('ue_ys')
    a.mov_st_d8('d1', 2, 'a2')

    a.label('ue_atk')
    # If very close (|dx|<24 and |dy|<24), hurt player occasionally
    a.cmp_imm8_d(24, 'd0')
    a.bgt('ue_next')
    a.mov_ld_abs24('v_tick', 'd0')
    a.and_imm16_d(15, 'd0')
    a.bne('ue_next')
    a.mov_ld_abs24('v_hp', 'd0')
    a.add_imm8_d(-4, 'd0')
    a.bgt('ue_hpok')
    a.mov_imm16_d(0, 'd0')
    a.mov_imm16_d(1, 'd1')
    a.mov_st_abs24('d1', 'v_gameover')
    a.label('ue_hpok')
    a.mov_st_abs24('d0', 'v_hp')

    a.label('ue_next')
    a.add_imm8_a(16, 'a2')
    a.add_imm8_d(-1, 'd3')
    a.bne('ue_lp')
    a.rts()

    # ================================================================
    # RENDER 3D PORTAL VIEW (102 x 48)
    # ================================================================
    a.label('render_3d')
    # Init ytop[0..101] = 0, ybot[0..101] = 48, zbuf[0..101] = 0x7fff
    a.mov_imm24_a('v_ytop', 'a0')
    a.mov_imm24_a('v_ybot', 'a1')
    a.mov_imm24_a('v_zbuf', 'a2')
    a.mov_imm16_d(0, 'd0')
    a.mov_imm16_d(48, 'd1')
    a.mov_imm16_d(0x7fff, 'd2')
    a.mov_imm16_d(0, 'd3')
    a.label('r3d_init_lp')
    a.movb_st_idx('d0', 'd3', 'a0')
    a.movb_st_idx('d1', 'd3', 'a1')
    a.add_imm8_d(1, 'd3')
    a.cmp_imm8_d(102, 'd3')
    a.blt('r3d_init_lp')

    # Fix zbuf init (204 bytes = 102 words)
    a.mov_imm24_a('v_zbuf', 'a2')
    a.mov_imm16_d(0, 'd3')
    a.label('r3d_zb_lp')
    a.mov_st_idx('d2', 'd3', 'a2')
    a.add_imm8_d(2, 'd3')
    a.cmp_imm16_d(204, 'd3')
    a.blt('r3d_zb_lp')

    # Cache camera cos/sin and player 1/16 pos
    a.mov_ld_abs24('v_pa', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_cos', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_st_abs24('d1', 'v_cam_cos')
    a.mov_imm24_a('t_sin', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_st_abs24('d1', 'v_cam_sin')

    a.mov_ld_abs24('v_px', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_cam_px')
    a.mov_ld_abs24('v_py', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_cam_py')

    # Clear sec_seen[0..NS-1]
    a.mov_imm24_a('v_sec_seen', 'a0')
    a.mov_imm16_d(0, 'd0')
    a.mov_imm16_d(0, 'd1')
    a.label('r3d_seen_lp')
    a.mov_st_idx('d0', 'd1', 'a0')
    a.add_imm8_d(2, 'd1')
    a.cmp_imm8_d(len(S) * 2, 'd1')
    a.blt('r3d_seen_lp')

    # Push initial portal (psec, x0=0, x1=102) onto v_pq
    a.mov_imm24_a('v_pq', 'a0')
    a.mov_ld_abs24('v_psec', 'd0')
    a.mov_st_d8('d0', 0, 'a0')
    a.mov_imm16_d(0, 'd0')
    a.mov_st_d8('d0', 2, 'a0')
    a.mov_imm16_d(102, 'd0')
    a.mov_st_d8('d0', 4, 'a0')
    a.mov_imm16_d(0, 'd0')
    a.mov_st_abs24('d0', 'v_pq_head')
    a.mov_imm16_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_pq_tail')

    # Portal BFS loop
    a.label('r3d_pq_lp')
    a.mov_ld_abs24('v_pq_head', 'd0')
    a.mov_ld_abs24('v_pq_tail', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('r3d_sprites')

    # Pop entry: offset = head * 8
    a.mov_dd('d0', 'd2')
    a.add_dd('d2', 'd2'); a.add_dd('d2', 'd2'); a.add_dd('d2', 'd2')
    a.add_imm8_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_pq_head')

    a.mov_imm24_a('v_pq', 'a0')
    a.add_da('d2', 'a0')
    a.mov_ld_d8(0, 'a0', 'd0')  # sec
    a.mov_st_abs24('d0', 'v_cur_sec')
    a.mov_ld_d8(2, 'a0', 'd1')  # win_x0
    a.mov_st_abs24('d1', 'v_win_x0')
    a.mov_ld_d8(4, 'a0', 'd2')  # win_x1
    a.mov_st_abs24('d2', 'v_win_x1')

    # Mark sector seen (prevents infinite cycles in hall loop)
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('v_sec_seen', 'a1')
    a.mov_ld_idx('d0', 'a1', 'd3')
    a.cmp_imm8_d(0, 'd3')
    a.bne('r3d_pq_lp')
    a.mov_imm16_d(1, 'd3')
    a.mov_st_idx('d3', 'd0', 'a1')

    # Iterate walls w0..w1-1 of v_cur_sec
    a.mov_imm24_a('t_sec_w0', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_imm24_a('t_sec_w1', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')
    a.mov_st_abs24('d1', 'v_w_idx')
    a.mov_st_abs24('d2', 'v_w_end')

    a.label('r3d_wall_lp')
    a.mov_ld_abs24('v_w_idx', 'd0')
    a.mov_ld_abs24('v_w_end', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('r3d_pq_lp')

    a.jsr('draw_wall')

    a.mov_ld_abs24('v_w_idx', 'd0')
    a.add_imm8_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_w_idx')
    a.bra('r3d_wall_lp')

    # ---- Sprites & Weapon ----
    a.label('r3d_sprites')
    a.jsr('draw_sprites')
    a.jsr('draw_weapon')
    a.rts()

    # ================================================================
    # DRAW_WALL: renders wall v_w_idx within [v_win_x0, v_win_x1)
    # ================================================================
    a.label('draw_wall')
    a.mov_ld_abs24('v_w_idx', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_wall_a', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')  # va*2
    a.mov_imm24_a('t_wall_b', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')  # vb*2

    a.mov_st_abs24('d2', 'v_dw_vb2')
    # Transform vertex A -> (tx1, tz1) with per-frame cache
    a.mov_imm24_a('v_vx_stamp', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd0')
    a.mov_ld_abs24('v_tick', 'd3')
    a.cmp_dd('d3', 'd0')
    a.beq('dw_va_hit')
    a.mov_st_idx('d3', 'd1', 'a0')
    a.mov_st_abs24('d1', 'v_tmp1')
    a.mov_imm24_a('t_vx', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd0')
    a.mov_imm24_a('t_vy', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd3')
    a.jsr('xform_pt')  # returns d0=tx, d1=tz
    a.mov_ld_abs24('v_tmp1', 'd2')
    a.mov_imm24_a('v_vx_tx', 'a0')
    a.mov_st_idx('d0', 'd2', 'a0')
    a.mov_imm24_a('v_vx_tz', 'a0')
    a.mov_st_idx('d1', 'd2', 'a0')
    a.bra('dw_va_done')
    a.label('dw_va_hit')
    a.mov_imm24_a('v_vx_tx', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd0')
    a.mov_imm24_a('v_vx_tz', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd1')
    a.label('dw_va_done')
    a.mov_st_abs24('d0', 'v_tx1')
    a.mov_st_abs24('d1', 'v_tz1')

    # Transform vertex B -> (tx2, tz2) with per-frame cache
    a.mov_ld_abs24('v_dw_vb2', 'd2')
    a.mov_imm24_a('v_vx_stamp', 'a0')
    a.mov_ld_idx('d2', 'a0', 'd0')
    a.mov_ld_abs24('v_tick', 'd3')
    a.cmp_dd('d3', 'd0')
    a.beq('dw_vb_hit')
    a.mov_st_idx('d3', 'd2', 'a0')
    a.mov_imm24_a('t_vx', 'a0')
    a.mov_ld_idx('d2', 'a0', 'd0')
    a.mov_imm24_a('t_vy', 'a0')
    a.mov_ld_idx('d2', 'a0', 'd3')
    a.jsr('xform_pt')
    a.mov_ld_abs24('v_dw_vb2', 'd2')
    a.mov_imm24_a('v_vx_tx', 'a0')
    a.mov_st_idx('d0', 'd2', 'a0')
    a.mov_imm24_a('v_vx_tz', 'a0')
    a.mov_st_idx('d1', 'd2', 'a0')
    a.bra('dw_vb_done')
    a.label('dw_vb_hit')
    a.mov_imm24_a('v_vx_tx', 'a0')
    a.mov_ld_idx('d2', 'a0', 'd0')
    a.mov_imm24_a('v_vx_tz', 'a0')
    a.mov_ld_idx('d2', 'a0', 'd1')
    a.label('dw_vb_done')
    a.mov_st_abs24('d0', 'v_tx2')
    a.mov_st_abs24('d1', 'v_tz2')

    # If both tz1 < 4 and tz2 < 4, skip
    a.mov_ld_abs24('v_tz1', 'd2')
    a.cmp_imm8_d(4, 'd2')
    a.bge('dw_vis_z')
    a.cmp_imm8_d(4, 'd1')
    a.bge('dw_vis_z')
    a.rts()

    a.label('dw_vis_z')
    # Near-plane clip at Z_NEAR = 4
    a.cmp_imm8_d(4, 'd2')
    a.bge('dw_z1_ok')
    # Clip P1 toward P2: t = (4 - tz1) / (tz2 - tz1)
    # tx1 = tx1 + (tx2 - tx1) * (4 - tz1) / (tz2 - tz1)
    a.mov_ld_abs24('v_tz2', 'd0')
    a.sub_dd('d2', 'd0')  # d0 = tz2 - tz1 (>0)
    a.mov_imm16_d(4, 'd1')
    a.sub_dd('d2', 'd1')  # d1 = 4 - tz1 (>0)
    a.mov_ld_abs24('v_tx2', 'd2')
    a.mov_ld_abs24('v_tx1', 'd3')
    a.sub_dd('d3', 'd2')  # d2 = tx2 - tx1
    a.jsr('mul_div_signed')  # (d2 * d1) / d0 -> d0
    a.mov_ld_abs24('v_tx1', 'd3')
    a.add_dd('d0', 'd3')
    a.mov_st_abs24('d3', 'v_tx1')
    a.mov_imm16_d(4, 'd0')
    a.mov_st_abs24('d0', 'v_tz1')
    a.bra('dw_proj')

    a.label('dw_z1_ok')
    a.mov_ld_abs24('v_tz2', 'd1')
    a.cmp_imm8_d(4, 'd1')
    a.bge('dw_proj')
    # Clip P2 toward P1: (tx1 - tx2) * (4 - tz2) / (tz1 - tz2)
    a.mov_ld_abs24('v_tz1', 'd0')
    a.sub_dd('d1', 'd0')  # d0 = tz1 - tz2 (>0)
    a.mov_imm16_d(4, 'd2')
    a.sub_dd('d1', 'd2')  # d2 = 4 - tz2 (>0)
    a.mov_dd('d2', 'd1')
    a.mov_ld_abs24('v_tx1', 'd2')
    a.mov_ld_abs24('v_tx2', 'd3')
    a.sub_dd('d3', 'd2')  # d2 = tx1 - tx2
    a.jsr('mul_div_signed')
    a.mov_ld_abs24('v_tx2', 'd3')
    a.add_dd('d0', 'd3')
    a.mov_st_abs24('d3', 'v_tx2')
    a.mov_imm16_d(4, 'd0')
    a.mov_st_abs24('d0', 'v_tz2')

    a.label('dw_proj')
    # Project sx1 = 51 + (tx1 * 56) / tz1, sx2 = 51 + (tx2 * 56) / tz2
    a.mov_ld_abs24('v_tx1', 'd2')
    a.mov_imm16_d(56, 'd1')
    a.mov_ld_abs24('v_tz1', 'd0')
    a.jsr('mul_div_signed')
    a.add_imm8_d(51, 'd0')
    a.mov_st_abs24('d0', 'v_sx1')

    a.mov_ld_abs24('v_tx2', 'd2')
    a.mov_imm16_d(56, 'd1')
    a.mov_ld_abs24('v_tz2', 'd0')
    a.jsr('mul_div_signed')
    a.add_imm8_d(51, 'd0')
    a.mov_st_abs24('d0', 'v_sx2')

    # Backface cull: if sx1 >= sx2, skip!
    a.mov_ld_abs24('v_sx1', 'd1')
    a.cmp_dd('d0', 'd1')  # sx1 - sx2
    a.blt('dw_front')
    a.rts()

    a.label('dw_front')
    # Clamp [x0, x1) to [v_win_x0, v_win_x1)
    a.mov_ld_abs24('v_win_x0', 'd2')
    a.cmp_dd('d2', 'd1')  # sx1 - win_x0
    a.bge('dw_x0_ok')
    a.mov_dd('d2', 'd1')
    a.label('dw_x0_ok')
    a.mov_st_abs24('d1', 'v_x0')

    a.mov_ld_abs24('v_win_x1', 'd2')
    a.cmp_dd('d2', 'd0')  # sx2 - win_x1
    a.ble('dw_x1_ok')
    a.mov_dd('d2', 'd0')
    a.label('dw_x1_ok')
    a.mov_st_abs24('d0', 'v_x1')

    a.cmp_dd('d0', 'd1')  # x0 - x1
    a.blt('dw_has_cols')
    a.rts()

    a.label('dw_has_cols')
    # Compute endpoint screen Ys:
    # y_ceil = 24 - ((sec_c - pz) * 96) / tz
    # y_floor = 24 - ((sec_f - pz) * 96) / tz
    a.mov_ld_abs24('v_cur_sec', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('v_sec_c', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_ld_abs24('v_pz', 'd2')
    a.sub_dd('d2', 'd1')  # sec_c - pz
    a.mov_st_abs24('d1', 'v_dh_c')

    a.mov_imm24_a('v_sec_f', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.sub_dd('d2', 'd1')  # sec_f - pz
    a.mov_st_abs24('d1', 'v_dh_f')

    # Compute yc1, yc2, yf1, yf2
    a.mov_ld_abs24('v_dh_c', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz1', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_yc1')

    a.mov_ld_abs24('v_dh_c', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz2', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_yc2')

    a.mov_ld_abs24('v_dh_f', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz1', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_yf1')

    a.mov_ld_abs24('v_dh_f', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz2', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_yf2')

    # Check if portal (neighbor < 255)
    a.mov_ld_abs24('v_w_idx', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_wall_nb', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_st_abs24('d1', 'v_nb_sec')
    a.mov_imm24_a('t_wall_pat', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd2')
    a.mov_st_abs24('d2', 'v_w_pat')

    a.cmp_imm16_d(255, 'd1')
    a.bne('dw_portal_prep')
    a.jmp('dw_solid_prep')
    a.label('dw_portal_prep')

    # Portal: compute neighbor yc/yf
    a.add_dd('d1', 'd1')
    a.mov_imm24_a('v_sec_c', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd0')
    a.mov_ld_abs24('v_pz', 'd2')
    a.sub_dd('d2', 'd0')
    a.mov_st_abs24('d0', 'v_dh_nc')

    a.mov_imm24_a('v_sec_f', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd0')
    a.sub_dd('d2', 'd0')
    a.mov_st_abs24('d0', 'v_dh_nf')

    a.mov_ld_abs24('v_dh_nc', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz1', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_nyc1')

    a.mov_ld_abs24('v_dh_nc', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz2', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_nyc2')

    a.mov_ld_abs24('v_dh_nf', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz1', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_nyf1')

    a.mov_ld_abs24('v_dh_nf', 'd2')
    a.mov_imm16_d(96, 'd1')
    a.mov_ld_abs24('v_tz2', 'd0')
    a.jsr('mul_div_signed')
    a.mov_imm16_d(24, 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_nyf2')

    a.label('dw_solid_prep')
    # dx_span = sx2 - sx1 (> 0), t_num = x0 - sx1 (>= 0)
    a.mov_ld_abs24('v_sx2', 'd0')
    a.mov_ld_abs24('v_sx1', 'd1')
    a.sub_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_dx_span')

    a.mov_ld_abs24('v_x0', 'd0')
    a.mov_st_abs24('d0', 'v_col_x')
    a.sub_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_tnum')

    # Initialize DDA for yc, yf, and (tz if solid else nyc, nyf)
    a.mov_ld_abs24('v_yc1', 'd2')
    a.mov_ld_abs24('v_yc2', 'd1')
    a.mov_imm24_a('v_yc', 'a0')
    a.jsr('dda_init')

    a.mov_ld_abs24('v_yf1', 'd2')
    a.mov_ld_abs24('v_yf2', 'd1')
    a.mov_imm24_a('v_yf', 'a0')
    a.jsr('dda_init')

    a.mov_ld_abs24('v_nb_sec', 'd0')
    a.cmp_imm16_d(255, 'd0')
    a.bne('dw_prep_portal')
    a.mov_ld_abs24('v_tz1', 'd2')
    a.mov_ld_abs24('v_tz2', 'd1')
    a.mov_imm24_a('v_tz', 'a0')
    a.jsr('dda_init')
    a.bra('dw_col_lp')

    a.label('dw_prep_portal')
    a.mov_ld_abs24('v_nyc1', 'd2')
    a.mov_ld_abs24('v_nyc2', 'd1')
    a.mov_imm24_a('v_nyc', 'a0')
    a.jsr('dda_init')

    a.mov_ld_abs24('v_nyf1', 'd2')
    a.mov_ld_abs24('v_nyf2', 'd1')
    a.mov_imm24_a('v_nyf', 'a0')
    a.jsr('dda_init')

    # Column loop: x = v_x0 .. v_x1 - 1
    a.label('dw_col_lp')
    a.mov_ld_abs24('v_col_x', 'd0')
    a.mov_ld_abs24('v_x1', 'd1')
    a.cmp_dd('d1', 'd0')
    a.blt('dw_col_ok')
    a.jmp('dw_col_done')
    a.label('dw_col_ok')

    # Check if ytop[x] < ybot[x]
    a.mov_imm24_a('v_ytop', 'a0')
    a.movbu_ld_idx('d0', 'a0', 'd1')  # yt
    a.mov_imm24_a('v_ybot', 'a0')
    a.movbu_ld_idx('d0', 'a0', 'd2')  # yb
    a.cmp_dd('d2', 'd1')
    a.blt('dw_col_vis')
    a.jmp('dw_col_next')
    a.label('dw_col_vis')
    a.mov_st_abs24('d1', 'v_yt')
    a.mov_st_abs24('d2', 'v_yb')

    a.mov_ld_abs24('v_col_x', 'd0')
    a.mov_st_abs24('d0', 'v_arg_x')

    # Floor: NUKE acid stipple or sparse CBM perspective dots (fb is already 0x00!)
    a.mov_ld_abs24('v_cur_sec', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_sec_k', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd0')
    a.cmp_imm8_d(3, 'd0')  # NUKE=3
    a.bne('dw_floor_dots')

    a.mov_ld_abs24('v_yf', 'd0')
    a.mov_ld_abs24('v_yt', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_f_ok')
    a.mov_dd('d1', 'd0')
    a.label('dw_f_ok')
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.mov_ld_abs24('v_yb', 'd0')
    a.mov_st_abs24('d0', 'v_arg_y1')
    a.mov_ld_abs24('v_col_x', 'd0')
    a.and_imm16_d(1, 'd0')
    a.beq('dw_nk1')
    a.mov_imm16_d(0x44, 'd0')
    a.bra('dw_f_draw')
    a.label('dw_nk1')
    a.mov_imm16_d(0x11, 'd0')
    a.label('dw_f_draw')
    a.mov_st_abs24('d0', 'v_arg_pat')
    a.jsr('vline')
    a.bra('dw_floor_done')

    a.label('dw_floor_dots')
    # CBM-style perspective floor dot rows (y = 24,28,32,36,40,44) on x % 4 == 0
    a.mov_ld_abs24('v_col_x', 'd0')
    a.and_imm16_d(3, 'd0')
    a.bne('dw_floor_done')
    a.mov_ld_abs24('v_yf', 'd0')
    a.mov_ld_abs24('v_yt', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_fd_y0')
    a.mov_dd('d1', 'd0')
    a.label('dw_fd_y0')
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.mov_ld_abs24('v_yb', 'd0')
    a.mov_st_abs24('d0', 'v_arg_y1')
    a.mov_imm16_d(0x11, 'd0')
    a.mov_st_abs24('d0', 'v_arg_pat')
    a.jsr('vline')
    a.label('dw_floor_done')

    # Solid wall or portal?
    a.mov_ld_abs24('v_nb_sec', 'd0')
    a.cmp_imm16_d(255, 'd0')
    a.beq('dw_solid_col')
    a.jmp('dw_portal_col')
    a.label('dw_solid_col')

    # Solid wall: [max(yc, yt), min(yf, yb))
    a.mov_ld_abs24('v_yc', 'd0')
    a.mov_ld_abs24('v_yt', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_sw_y0')
    a.mov_dd('d1', 'd0')
    a.label('dw_sw_y0')
    a.mov_st_abs24('d0', 'v_arg_y0')

    a.mov_ld_abs24('v_yf', 'd0')
    a.mov_ld_abs24('v_yb', 'd1')
    a.cmp_dd('d1', 'd0')
    a.ble('dw_sw_y1')
    a.mov_dd('d1', 'd0')
    a.label('dw_sw_y1')
    a.mov_st_abs24('d0', 'v_arg_y1')

    # CBM-style walls: solid sun-facing (0xff), barred doors (0x44), or outline-only (0x00 + edges/corners)
    a.jsr('pick_wall_pat')
    a.mov_ld_abs24('v_arg_pat', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.beq('dw_sw_outline')
    a.jsr('vline')
    a.label('dw_sw_outline')

    # Draw 1px top & bottom outline on solid wall
    a.jsr('draw_wall_edges')

    # Update zbuf[x] = min(zbuf[x], v_tz)
    a.mov_ld_abs24('v_tz', 'd0')
    a.mov_ld_abs24('v_col_x', 'd1')
    a.add_dd('d1', 'd1')
    a.mov_imm24_a('v_zbuf', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd2')
    a.cmp_dd('d2', 'd0')
    a.bge('dw_zb_skip')
    a.mov_st_idx('d0', 'd1', 'a0')
    a.label('dw_zb_skip')
    a.jmp('dw_col_next')

    a.label('dw_portal_col')

    # Upper wall if nyc > yc: [max(yc, yt), min(nyc, yb))
    a.mov_ld_abs24('v_yc', 'd0')
    a.mov_ld_abs24('v_nyc', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_no_up')
    a.mov_ld_abs24('v_yt', 'd2')
    a.cmp_dd('d2', 'd0')
    a.bge('dw_uy0')
    a.mov_dd('d2', 'd0')
    a.label('dw_uy0')
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.mov_ld_abs24('v_yb', 'd2')
    a.cmp_dd('d2', 'd1')
    a.ble('dw_uy1')
    a.mov_dd('d2', 'd1')
    a.label('dw_uy1')
    a.mov_st_abs24('d1', 'v_arg_y1')
    a.jsr('pick_wall_pat')
    a.mov_ld_abs24('v_arg_pat', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.beq('dw_up_edge')
    a.jsr('vline')
    a.label('dw_up_edge')
    # 1px outline at nyc if yt <= nyc < yb
    a.mov_ld_abs24('v_nyc', 'd0')
    a.mov_ld_abs24('v_yt', 'd1')
    a.cmp_dd('d1', 'd0')
    a.blt('dw_no_up')
    a.mov_ld_abs24('v_yb', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_no_up')
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.jsr('set_px')
    a.label('dw_no_up')

    # Lower wall if nyf < yf: [max(nyf, yt), min(yf, yb))
    a.mov_ld_abs24('v_nyf', 'd0')
    a.mov_ld_abs24('v_yf', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_no_lo')
    a.mov_ld_abs24('v_yt', 'd2')
    a.cmp_dd('d2', 'd0')
    a.bge('dw_ly0')
    a.mov_dd('d2', 'd0')
    a.label('dw_ly0')
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.mov_ld_abs24('v_yb', 'd2')
    a.cmp_dd('d2', 'd1')
    a.ble('dw_ly1')
    a.mov_dd('d2', 'd1')
    a.label('dw_ly1')
    a.mov_st_abs24('d1', 'v_arg_y1')
    a.jsr('pick_wall_pat')
    a.mov_ld_abs24('v_arg_pat', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.beq('dw_lo_edge')
    a.jsr('vline')
    a.label('dw_lo_edge')
    # 1px outline at nyf if yt <= nyf < yb
    a.mov_ld_abs24('v_nyf', 'd0')
    a.mov_ld_abs24('v_yt', 'd1')
    a.cmp_dd('d1', 'd0')
    a.blt('dw_no_lo')
    a.mov_ld_abs24('v_yb', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_no_lo')
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.jsr('set_px')
    a.label('dw_no_lo')

    # Update ytop[x] = max(yt, nyc, yc), ybot[x] = min(yb, nyf, yf)
    a.mov_ld_abs24('v_yt', 'd0')
    a.mov_ld_abs24('v_yc', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_yt1')
    a.mov_dd('d1', 'd0')
    a.label('dw_yt1')
    a.mov_ld_abs24('v_nyc', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dw_yt2')
    a.mov_dd('d1', 'd0')
    a.label('dw_yt2')
    a.cmp_imm8_d(48, 'd0')
    a.ble('dw_yt3')
    a.mov_imm16_d(48, 'd0')
    a.label('dw_yt3')
    a.mov_ld_abs24('v_col_x', 'd2')
    a.mov_imm24_a('v_ytop', 'a0')
    a.movb_st_idx('d0', 'd2', 'a0')

    a.mov_ld_abs24('v_yb', 'd0')
    a.mov_ld_abs24('v_yf', 'd1')
    a.cmp_dd('d1', 'd0')
    a.ble('dw_yb1')
    a.mov_dd('d1', 'd0')
    a.label('dw_yb1')
    a.mov_ld_abs24('v_nyf', 'd1')
    a.cmp_dd('d1', 'd0')
    a.ble('dw_yb2')
    a.mov_dd('d1', 'd0')
    a.label('dw_yb2')
    a.cmp_imm8_d(0, 'd0')
    a.bge('dw_yb3')
    a.mov_imm16_d(0, 'd0')
    a.label('dw_yb3')
    a.mov_imm24_a('v_ybot', 'a0')
    a.movb_st_idx('d0', 'd2', 'a0')

    a.label('dw_col_next')
    # Advance DDA channels
    def emit_dda_step(p, lbl_ok):
        a.mov_ld_abs24(f'{p}', 'd0')
        a.mov_ld_abs24(f'{p}_sq', 'd1')
        a.add_dd('d1', 'd0')
        a.mov_ld_abs24(f'{p}_err', 'd2')
        a.mov_ld_abs24(f'{p}_sr', 'd1')
        a.add_dd('d1', 'd2')
        a.mov_ld_abs24('v_dx_span', 'd1')
        a.cmp_dd('d1', 'd2')
        a.blt(lbl_ok)
        a.sub_dd('d1', 'd2')
        a.mov_ld_abs24(f'{p}_dir', 'd1')
        a.add_dd('d1', 'd0')
        a.label(lbl_ok)
        a.mov_st_abs24('d0', f'{p}')
        a.mov_st_abs24('d2', f'{p}_err')

    emit_dda_step('v_yc', 'dda_yc_ok')
    emit_dda_step('v_yf', 'dda_yf_ok')
    a.mov_ld_abs24('v_nb_sec', 'd0')
    a.cmp_imm16_d(255, 'd0')
    a.bne('dda_step_portal')
    emit_dda_step('v_tz', 'dda_tz_ok')
    a.bra('dda_step_done')
    a.label('dda_step_portal')
    emit_dda_step('v_nyc', 'dda_nyc_ok')
    emit_dda_step('v_nyf', 'dda_nyf_ok')
    a.label('dda_step_done')

    a.mov_ld_abs24('v_col_x', 'd0')
    a.add_imm8_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_col_x')
    a.jmp('dw_col_lp')

    a.label('dw_col_done')
    # If portal, push (v_nb_sec, v_x0, v_x1) onto v_pq
    a.mov_ld_abs24('v_nb_sec', 'd0')
    a.cmp_imm16_d(255, 'd0')
    a.beq('dw_ret')
    a.mov_ld_abs24('v_pq_tail', 'd1')
    a.cmp_imm8_d(60, 'd1')
    a.bge('dw_ret')
    a.mov_dd('d1', 'd2')
    a.add_dd('d2', 'd2'); a.add_dd('d2', 'd2'); a.add_dd('d2', 'd2')
    a.add_imm8_d(1, 'd1')
    a.mov_st_abs24('d1', 'v_pq_tail')
    a.mov_imm24_a('v_pq', 'a0')
    a.add_da('d2', 'a0')
    a.mov_st_d8('d0', 0, 'a0')
    a.mov_ld_abs24('v_x0', 'd0')
    a.mov_st_d8('d0', 2, 'a0')
    a.mov_ld_abs24('v_x1', 'd0')
    a.mov_st_d8('d0', 4, 'a0')
    a.label('dw_ret')
    a.rts()

    # ================================================================
    # PICK_WALL_PAT: sets v_arg_pat based on wall texture & column x
    # ================================================================
    a.label('pick_wall_pat')
    a.mov_ld_abs24('v_col_x', 'd0')
    a.mov_ld_abs24('v_sx1', 'd1')
    a.cmp_dd('d1', 'd0')
    a.beq('pwp_edge')
    a.mov_ld_abs24('v_sx2', 'd1')
    a.add_imm8_d(-1, 'd1')
    a.cmp_dd('d1', 'd0')
    a.beq('pwp_edge')

    a.mov_ld_abs24('v_w_pat', 'd1')
    a.and_imm16_d(0xff, 'd1')
    a.mov_st_abs24('d1', 'v_arg_pat')
    a.rts()
    a.label('pwp_edge')
    a.mov_imm16_d(0xff, 'd0')
    a.mov_st_abs24('d0', 'v_arg_pat')
    a.rts()

    # ================================================================
    # DRAW_WALL_EDGES: fast 1px top/bottom outline on walls using set_px
    # ================================================================
    a.label('draw_wall_edges')
    a.mov_ld_abs24('v_yc', 'd0')
    a.mov_ld_abs24('v_yt', 'd1')
    a.cmp_dd('d1', 'd0')
    a.blt('dwe_bot')
    a.mov_ld_abs24('v_yb', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dwe_bot')
    a.jsr('set_px_inbounds')

    a.label('dwe_bot')
    a.mov_ld_abs24('v_yf', 'd0')
    a.add_imm8_d(-1, 'd0')
    a.mov_ld_abs24('v_yt', 'd1')
    a.cmp_dd('d1', 'd0')
    a.blt('dwe_ret')
    a.mov_ld_abs24('v_yb', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bge('dwe_ret')
    a.jsr('set_px_inbounds')
    a.label('dwe_ret')
    a.rts()

    # ================================================================
    # DDA_INIT: d2 = y1, d1 = y2, a0 = &dda (val, sq, sr, err, dir)
    # Uses v_tnum, v_dx_span. Clobbers d0-d3, a0.
    # ================================================================
    a.label('dda_init')
    a.mov_st_abs24('d2', 'v_ly_y1')  # save y1
    a.sub_dd('d2', 'd1')  # d1 = y2 - y1
    a.mov_imm16_d(1, 'd3')  # dir = 1
    a.cmp_imm8_d(0, 'd1')
    a.bge('ddai_pos')
    a.not_d('d1')
    a.add_imm8_d(1, 'd1')
    a.mov_imm16_d(-1, 'd3')  # dir = -1
    a.label('ddai_pos')
    a.mov_st_abs24('d1', 'v_tmp1')  # abs_dy
    a.mov_st_abs24('d3', 'v_tmp2')  # dir

    # step_q = abs_dy // dx_span, step_r = abs_dy % dx_span
    a.mov_imm16_d(0, 'd0')
    a.mov_d_mdr('d0')
    a.mov_ld_abs24('v_dx_span', 'd0')
    a.divu('d0', 'd1')  # d1 = step_q, MDR = step_r
    a.mov_mdr_d('d2')   # d2 = step_r
    a.cmp_imm8_d(0, 'd3')
    a.bge('ddai_sq_ok')
    a.not_d('d1')
    a.add_imm8_d(1, 'd1')
    a.label('ddai_sq_ok')

    # Store sq at +2, sr at +4, dir at +8
    a.add_imm8_a(2, 'a0')
    a.mov_st_ind('d1', 'a0')
    a.add_imm8_a(2, 'a0')
    a.mov_st_ind('d2', 'a0')
    a.add_imm8_a(4, 'a0')
    a.mov_st_ind('d3', 'a0')
    a.add_imm8_a(-8, 'a0')  # back to +0

    # Initial val & err at t0 = v_tnum
    a.mov_ld_abs24('v_tnum', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bne('ddai_t0_nz')
    a.mov_ld_abs24('v_ly_y1', 'd1')
    a.mov_imm16_d(0, 'd2')
    a.bra('ddai_store')

    a.label('ddai_t0_nz')
    a.mov_ld_abs24('v_tmp1', 'd1')  # abs_dy
    a.mulu('d0', 'd1')  # MDR:d1 = abs_dy * t0
    a.mov_ld_abs24('v_dx_span', 'd0')
    a.divu('d0', 'd1')  # d1 = q0, MDR = err
    a.mov_mdr_d('d2')   # err
    a.mov_ld_abs24('v_tmp2', 'd3')  # dir
    a.mov_ld_abs24('v_ly_y1', 'd0')
    a.cmp_imm8_d(0, 'd3')
    a.blt('ddai_sub')
    a.add_dd('d0', 'd1')  # y1 + q0
    a.bra('ddai_store')
    a.label('ddai_sub')
    a.sub_dd('d1', 'd0')  # d0 = y1 - q0
    a.mov_dd('d0', 'd1')

    a.label('ddai_store')
    a.mov_st_ind('d1', 'a0')  # val at +0
    a.add_imm8_a(6, 'a0')
    a.mov_st_ind('d2', 'a0')  # err at +6
    a.rts()

    # ================================================================
    # XFORM_PT: d0 = vx (1/16), d3 = vy (1/16) -> d0 = tx, d1 = tz
    # ================================================================
    a.label('xform_pt')
    a.mov_ld_abs24('v_cam_px', 'd1')
    a.sub_dd('d1', 'd0')  # dx
    a.mov_st_abs24('d0', 'v_tdx')
    a.mov_ld_abs24('v_cam_py', 'd1')
    a.sub_dd('d1', 'd3')  # dy
    a.mov_st_abs24('d3', 'v_tdy')

    # tz = (dx*cos + dy*sin) >> 8
    a.mov_ld_abs24('v_cam_cos', 'd1')
    a.mul('d1', 'd0')
    a.mov_mdr_d('d2')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.and_imm16_d(0xff, 'd0')
    a.mov_imm16_d(256, 'd1')
    a.mul('d1', 'd2')
    a.add_dd('d2', 'd0')
    a.mov_st_abs24('d0', 'v_ttz')

    a.mov_ld_abs24('v_tdy', 'd0')
    a.mov_ld_abs24('v_cam_sin', 'd1')
    a.mul('d1', 'd0')
    a.mov_mdr_d('d2')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.and_imm16_d(0xff, 'd0')
    a.mov_imm16_d(256, 'd1')
    a.mul('d1', 'd2')
    a.add_dd('d2', 'd0')
    a.mov_ld_abs24('v_ttz', 'd1')
    a.add_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_ttz')

    # tx = (-dx*sin + dy*cos) >> 8
    a.mov_ld_abs24('v_tdy', 'd0')
    a.mov_ld_abs24('v_cam_cos', 'd1')
    a.mul('d1', 'd0')
    a.mov_mdr_d('d2')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.and_imm16_d(0xff, 'd0')
    a.mov_imm16_d(256, 'd1')
    a.mul('d1', 'd2')
    a.add_dd('d2', 'd0')
    a.mov_st_abs24('d0', 'v_ttx')

    a.mov_ld_abs24('v_tdx', 'd0')
    a.mov_ld_abs24('v_cam_sin', 'd1')
    a.mul('d1', 'd0')
    a.mov_mdr_d('d2')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.and_imm16_d(0xff, 'd0')
    a.mov_imm16_d(256, 'd1')
    a.mul('d1', 'd2')
    a.add_dd('d2', 'd0')
    a.mov_ld_abs24('v_ttx', 'd1')
    a.sub_dd('d0', 'd1')
    a.mov_dd('d1', 'd0')  # d0 = tx
    a.mov_ld_abs24('v_ttz', 'd1')  # d1 = tz
    a.rts()

    # ================================================================
    # MUL_DIV_SIGNED: (d2 * d1) / d0 -> d0 (d0 > 0, d1 >= 0, d2 signed)
    # ================================================================
    a.label('mul_div_signed')
    a.mov_imm16_d(0, 'd3')  # sign = 0
    a.cmp_imm8_d(0, 'd2')
    a.bge('mds_pos')
    a.not_d('d2')
    a.add_imm8_d(1, 'd2')
    a.mov_imm16_d(1, 'd3')
    a.label('mds_pos')
    a.mulu('d1', 'd2')  # MDR:d2 = |d2| * d1
    a.divu('d0', 'd2')  # d2 = quot
    a.cmp_imm8_d(0, 'd3')
    a.beq('mds_done')
    a.not_d('d2')
    a.add_imm8_d(1, 'd2')
    a.label('mds_done')
    a.mov_dd('d2', 'd0')
    a.rts()

    # ================================================================
    # DRAW_SPRITES: project active things & draw with zbuf occlusion
    # ================================================================
    a.label('draw_sprites')
    a.mov_imm16_d(0, 'd0')
    a.mov_st_abs24('d0', 'v_ds_ptr')
    a.mov_imm16_d(len(THINGS), 'd0')
    a.mov_st_abs24('d0', 'v_ds_cnt')

    a.label('dsp_lp')
    a.mov_ld_abs24('v_ds_cnt', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bgt('dsp_go')
    a.rts()

    a.label('dsp_go')
    a.add_imm8_d(-1, 'd0')
    a.mov_st_abs24('d0', 'v_ds_cnt')

    a.mov_imm24_a('v_things', 'a0')
    a.mov_ld_abs24('v_ds_ptr', 'd0')
    a.add_da('d0', 'a0')
    a.mov_ld_d8(8, 'a0', 'd0')  # hp
    a.cmp_imm8_d(0, 'd0')
    a.bgt('dsp_alive')
    a.jmp('dsp_adv')
    a.label('dsp_alive')

    a.mov_ld_d8(0, 'a0', 'd0')  # vx
    a.mov_ld_d8(2, 'a0', 'd3')  # vy
    a.jsr('xform_pt')  # d0=tx, d1=tz
    a.cmp_imm8_d(6, 'd1')
    a.bge('dsp_infront')
    a.jmp('dsp_adv')
    a.label('dsp_infront')
    a.mov_st_abs24('d0', 'v_ttx')
    a.mov_st_abs24('d1', 'v_ttz')

    # sx = 51 + (tx * 56) / tz
    a.mov_dd('d0', 'd2')
    a.mov_imm16_d(56, 'd1')
    a.mov_ld_abs24('v_ttz', 'd0')
    a.jsr('mul_div_signed')
    a.add_imm8_d(51, 'd0')
    a.mov_st_abs24('d0', 'v_ds_sx')

    # size = min(28, 320 / tz)
    a.mov_imm16_d(0, 'd2')
    a.mov_d_mdr('d2')
    a.mov_imm16_d(320, 'd2')
    a.mov_ld_abs24('v_ttz', 'd1')
    a.divu('d1', 'd2')
    a.cmp_imm8_d(4, 'd2')
    a.bge('dsp_sz1')
    a.mov_imm16_d(4, 'd2')
    a.label('dsp_sz1')
    a.cmp_imm8_d(28, 'd2')
    a.ble('dsp_sz2')
    a.mov_imm16_d(28, 'd2')
    a.label('dsp_sz2')
    a.mov_st_abs24('d2', 'v_ds_sz')

    # y0 = 24 - sz/2
    a.mov_dd('d2', 'd1')
    a.lsr('d1')
    a.mov_imm16_d(24, 'd0')
    a.sub_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_ds_y0')

    # x0 = sx - sz/2, x1 = sx + sz/2
    a.mov_ld_abs24('v_ds_sx', 'd0')
    a.sub_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_ds_x0')
    a.mov_ld_abs24('v_ds_sx', 'd0')
    a.add_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_ds_x1')

    # Sprite type * 8
    a.mov_imm24_a('v_things', 'a0')
    a.mov_ld_abs24('v_ds_ptr', 'd0')
    a.add_da('d0', 'a0')
    a.mov_ld_d8(6, 'a0', 'd0')
    a.add_dd('d0', 'd0')
    a.add_dd('d0', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_st_abs24('d0', 'v_ds_type')

    # Draw columns x = max(0, x0) .. min(102, x1) where tz < zbuf[x]
    a.mov_ld_abs24('v_ds_x0', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bge('dsp_cx0')
    a.mov_imm16_d(0, 'd0')
    a.label('dsp_cx0')
    a.mov_st_abs24('d0', 'v_col_x')

    a.label('dsp_col_lp')
    a.mov_ld_abs24('v_col_x', 'd0')
    a.cmp_imm8_d(102, 'd0')
    a.blt('dsp_cx_ok')
    a.jmp('dsp_adv')
    a.label('dsp_cx_ok')
    a.mov_ld_abs24('v_ds_x1', 'd1')
    a.cmp_dd('d1', 'd0')
    a.blt('dsp_x1_ok')
    a.jmp('dsp_adv')
    a.label('dsp_x1_ok')

    a.add_dd('d0', 'd0')
    a.mov_imm24_a('v_zbuf', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.mov_ld_abs24('v_ttz', 'd2')
    a.cmp_dd('d1', 'd2')
    a.blt('dsp_z_ok')
    a.jmp('dsp_col_n')
    a.label('dsp_z_ok')

    # sc = ((col_x - ds_x0) * 8) / sz
    a.mov_ld_abs24('v_col_x', 'd0')
    a.mov_ld_abs24('v_ds_x0', 'd1')
    a.sub_dd('d1', 'd0')
    a.add_dd('d0', 'd0')
    a.add_dd('d0', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm16_d(0, 'd2')
    a.mov_d_mdr('d2')
    a.mov_ld_abs24('v_ds_sz', 'd1')
    a.divu('d1', 'd0')
    a.cmp_imm8_d(7, 'd0')
    a.ble('dsp_sc_ok')
    a.mov_imm16_d(7, 'd0')
    a.label('dsp_sc_ok')

    a.mov_ld_abs24('v_ds_type', 'd1')
    a.add_dd('d1', 'd0')
    a.mov_imm24_a('t_sprites', 'a0')
    a.movbu_ld_idx('d0', 'a0', 'd3')
    a.cmp_imm8_d(0, 'd3')
    a.bne('dsp_px_ok')
    a.jmp('dsp_col_n')
    a.label('dsp_px_ok')

    a.mov_ld_abs24('v_col_x', 'd0')
    a.mov_st_abs24('d0', 'v_arg_x')
    a.mov_imm16_d(0xff, 'd0')
    a.mov_st_abs24('d0', 'v_arg_pat')

    # Loop rows r = 0..7 in v_tmp2, mask in v_tmp1
    a.mov_st_abs24('d3', 'v_tmp1')
    a.mov_imm16_d(0, 'd0')
    a.mov_st_abs24('d0', 'v_tmp2')

    a.label('dsp_row_lp')
    a.mov_ld_abs24('v_tmp1', 'd3')
    a.cmp_imm8_d(0, 'd3')
    a.beq('dsp_col_n')
    a.mov_dd('d3', 'd0')
    a.lsr('d3')
    a.mov_st_abs24('d3', 'v_tmp1')
    a.and_imm16_d(1, 'd0')
    a.beq('dsp_row_n')

    # ry0 = ds_y0 + (r * sz) >> 3
    a.mov_ld_abs24('v_tmp2', 'd0')
    a.mov_ld_abs24('v_ds_sz', 'd1')
    a.mulu('d1', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_ld_abs24('v_ds_y0', 'd2')
    a.add_dd('d2', 'd0')
    a.mov_st_abs24('d0', 'v_arg_y0')

    # ry1 = ds_y0 + ((r + 1) * sz) >> 3
    a.mov_ld_abs24('v_tmp2', 'd0')
    a.add_imm8_d(1, 'd0')
    a.mov_ld_abs24('v_ds_sz', 'd1')
    a.mulu('d1', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_ld_abs24('v_ds_y0', 'd2')
    a.add_dd('d2', 'd0')
    a.mov_ld_abs24('v_arg_y0', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bgt('dsp_ry1_ok')
    a.mov_dd('d1', 'd0')
    a.add_imm8_d(1, 'd0')
    a.label('dsp_ry1_ok')
    a.mov_st_abs24('d0', 'v_arg_y1')
    a.sub_dd('d1', 'd0')
    a.cmp_imm8_d(1, 'd0')
    a.bne('dsp_do_vl')
    a.jsr('set_px')
    a.bra('dsp_row_n')
    a.label('dsp_do_vl')
    a.jsr('vline')

    a.label('dsp_row_n')
    a.mov_ld_abs24('v_tmp2', 'd0')
    a.add_imm8_d(1, 'd0')
    a.cmp_imm8_d(8, 'd0')
    a.bge('dsp_col_n')
    a.mov_st_abs24('d0', 'v_tmp2')
    a.bra('dsp_row_lp')

    a.label('dsp_col_n')
    a.mov_ld_abs24('v_col_x', 'd0')
    a.add_imm8_d(1, 'd0')
    a.mov_st_abs24('d0', 'v_col_x')
    a.jmp('dsp_col_lp')

    a.label('dsp_adv')
    a.mov_ld_abs24('v_ds_ptr', 'd0')
    a.add_imm8_d(16, 'd0')
    a.mov_st_abs24('d0', 'v_ds_ptr')
    a.jmp('dsp_lp')

    # ================================================================
    # DRAW_WEAPON: fast byte-column 16x12 shotgun directly into pages 4 & 5
    # ================================================================
    a.label('draw_weapon')
    a.mov_imm16_d(43, 'd2')  # gx0
    a.mov_imm16_d(36, 'd3')  # gy0
    a.mov_ld_abs24('v_keys', 'd0')
    a.and_imm16_d(0xf0, 'd0')
    a.beq('dwep_nobob')
    a.mov_ld_abs24('v_tick', 'd0')
    a.lsr('d0')
    a.and_imm16_d(1, 'd0')
    a.add_dd('d0', 'd3')
    a.mov_ld_abs24('v_tick', 'd0')
    a.lsr('d0'); a.lsr('d0')
    a.and_imm16_d(1, 'd0')
    a.add_dd('d0', 'd2')
    a.label('dwep_nobob')
    a.mov_ld_abs24('v_fire_t', 'd0')
    a.lsr('d0')
    a.add_dd('d0', 'd3')
    # shift = gy0 - 32 (4..8)
    a.add_imm8_d(-32, 'd3')
    a.mov_st_abs24('d2', 'v_tmp1')  # gx0
    a.mov_st_abs24('d3', 'v_tmp2')  # shift

    a.mov_imm24_a('t_gun', 'a0')
    a.mov_imm24_a('v_fb', 'a1')
    a.add_imm16_a(4 * 102, 'a1')
    a.add_da('d2', 'a1')  # a1 = v_fb + 4*102 + gx0

    a.mov_imm16_d(0, 'd2')  # byte offset 0..30 (step 2)
    a.label('dwep_col_lp')
    a.mov_ld_idx('d2', 'a0', 'd0')  # 12-bit column mask
    a.mov_ld_abs24('v_tmp2', 'd1')  # shift count
    a.label('dwep_sh_lp')
    a.cmp_imm8_d(0, 'd1')
    a.beq('dwep_sh_done')
    a.add_dd('d0', 'd0')
    a.add_imm8_d(-1, 'd1')
    a.bra('dwep_sh_lp')
    a.label('dwep_sh_done')
    # low byte -> page 4
    a.movbu_ld_ind('a1', 'd3')
    a.or_dd('d0', 'd3')
    a.movb_st_ind('d3', 'a1')
    # high byte -> page 5 (a1 + 102)
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.add_imm16_a(102, 'a1')
    a.movbu_ld_ind('a1', 'd3')
    a.or_dd('d0', 'd3')
    a.movb_st_ind('d3', 'a1')
    a.add_imm16_a(-101, 'a1')  # next column on page 4 (-102 + 1)

    a.add_imm8_d(2, 'd2')
    a.cmp_imm8_d(32, 'd2')
    a.blt('dwep_col_lp')

    # Muzzle flash if v_fire_t > 2 (y=30..37: << 6 into page 3 bits 6..7 and page 4 bits 0..5)
    a.mov_ld_abs24('v_fire_t', 'd0')
    a.cmp_imm8_d(2, 'd0')
    a.ble('dwep_ret')

    a.mov_imm24_a('t_gun_flash', 'a0')
    a.mov_imm24_a('v_fb', 'a1')
    a.add_imm16_a(3 * 102, 'a1')
    a.mov_ld_abs24('v_tmp1', 'd1')
    a.add_da('d1', 'a1')
    a.mov_imm16_d(0, 'd2')
    a.label('dwep_fl_lp')
    a.movbu_ld_idx('d2', 'a0', 'd0')
    a.add_dd('d0', 'd0'); a.add_dd('d0', 'd0'); a.add_dd('d0', 'd0')
    a.add_dd('d0', 'd0'); a.add_dd('d0', 'd0'); a.add_dd('d0', 'd0')
    a.movbu_ld_ind('a1', 'd3')
    a.or_dd('d0', 'd3')
    a.movb_st_ind('d3', 'a1')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.add_imm16_a(102, 'a1')
    a.movbu_ld_ind('a1', 'd3')
    a.or_dd('d0', 'd3')
    a.movb_st_ind('d3', 'a1')
    a.add_imm16_a(-101, 'a1')
    a.add_imm8_d(1, 'd2')
    a.cmp_imm8_d(16, 'd2')
    a.blt('dwep_fl_lp')
    a.label('dwep_ret')
    a.rts()

    # ================================================================
    # DRAW_LINE: Bresenham from (v_dl_x0, v_dl_y0) to (v_dl_x1, v_dl_y1)
    # ================================================================
    a.label('draw_line')
    # dx = abs(x1 - x0), sx = 1 if x0 < x1 else -1
    a.mov_ld_abs24('v_dl_x1', 'd0')
    a.mov_ld_abs24('v_dl_x0', 'd1')
    a.sub_dd('d1', 'd0')
    a.mov_imm16_d(1, 'd2')
    a.cmp_imm8_d(0, 'd0')
    a.bge('dl_dx_pos')
    a.not_d('d0'); a.add_imm8_d(1, 'd0')
    a.mov_imm16_d(-1, 'd2')
    a.label('dl_dx_pos')
    a.mov_st_abs24('d0', 'v_dl_dx')
    a.mov_st_abs24('d2', 'v_dl_sx')

    # dy = -abs(y1 - y0), sy = 1 if y0 < y1 else -1
    a.mov_ld_abs24('v_dl_y1', 'd0')
    a.mov_ld_abs24('v_dl_y0', 'd1')
    a.sub_dd('d1', 'd0')
    a.mov_imm16_d(1, 'd2')
    a.cmp_imm8_d(0, 'd0')
    a.bge('dl_dy_pos')
    a.mov_imm16_d(-1, 'd2')
    a.bra('dl_dy_neg')
    a.label('dl_dy_pos')
    a.not_d('d0'); a.add_imm8_d(1, 'd0')
    a.label('dl_dy_neg')
    a.mov_st_abs24('d0', 'v_dl_dy')
    a.mov_st_abs24('d2', 'v_dl_sy')

    # err = dx + dy
    a.mov_ld_abs24('v_dl_dx', 'd1')
    a.add_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_dl_err')

    a.label('dl_lp')
    a.mov_ld_abs24('v_dl_x0', 'd0')
    a.mov_st_abs24('d0', 'v_arg_x')
    a.mov_ld_abs24('v_dl_y0', 'd0')
    a.mov_st_abs24('d0', 'v_arg_y0')
    a.jsr('set_px')

    a.mov_ld_abs24('v_dl_x0', 'd0')
    a.mov_ld_abs24('v_dl_x1', 'd1')
    a.cmp_dd('d1', 'd0')
    a.bne('dl_step')
    a.mov_ld_abs24('v_dl_y0', 'd0')
    a.mov_ld_abs24('v_dl_y1', 'd1')
    a.cmp_dd('d1', 'd0')
    a.beq('dl_ret')

    a.label('dl_step')
    a.mov_ld_abs24('v_dl_err', 'd2')
    a.add_dd('d2', 'd2')  # e2 = 2 * err

    # if e2 >= dy: err += dy; x0 += sx
    a.mov_ld_abs24('v_dl_dy', 'd0')
    a.cmp_dd('d0', 'd2')
    a.blt('dl_no_x')
    a.mov_ld_abs24('v_dl_err', 'd1')
    a.add_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_dl_err')
    a.mov_ld_abs24('v_dl_x0', 'd0')
    a.mov_ld_abs24('v_dl_sx', 'd1')
    a.add_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_dl_x0')
    a.label('dl_no_x')

    # if e2 <= dx: err += dx; y0 += sy
    a.mov_ld_abs24('v_dl_dx', 'd0')
    a.cmp_dd('d0', 'd2')
    a.ble('dl_do_y')
    a.jmp('dl_lp')
    a.label('dl_do_y')
    a.mov_ld_abs24('v_dl_err', 'd1')
    a.add_dd('d0', 'd1')
    a.mov_st_abs24('d1', 'v_dl_err')
    a.mov_ld_abs24('v_dl_y0', 'd0')
    a.mov_ld_abs24('v_dl_sy', 'd1')
    a.add_dd('d1', 'd0')
    a.mov_st_abs24('d0', 'v_dl_y0')
    a.jmp('dl_lp')
    a.label('dl_ret')
    a.rts()

    # ================================================================
    # RENDER_MAP: 102x48 wall-line automap centered on player
    # ================================================================
    a.label('render_map')
    a.mov_ld_abs24('v_px', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_cam_px')
    a.mov_ld_abs24('v_py', 'd0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_st_abs24('d0', 'v_cam_py')

    # Player arrow from (51, 24)
    a.mov_imm16_d(51, 'd0')
    a.mov_st_abs24('d0', 'v_dl_x0')
    a.mov_imm16_d(24, 'd0')
    a.mov_st_abs24('d0', 'v_dl_y0')
    a.mov_ld_abs24('v_pa', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_cos', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.asr('d1'); a.asr('d1'); a.asr('d1'); a.asr('d1')
    a.asr('d1'); a.asr('d1')  # cos*4 >> 8 = cos >> 6
    a.add_imm8_d(51, 'd1')
    a.mov_st_abs24('d1', 'v_dl_x1')
    a.mov_imm24_a('t_sin', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')
    a.asr('d1'); a.asr('d1'); a.asr('d1'); a.asr('d1')
    a.asr('d1'); a.asr('d1')
    a.add_imm8_d(24, 'd1')
    a.mov_st_abs24('d1', 'v_dl_y1')
    a.jsr('draw_line')

    # Loop over all walls w = 0..len(W)-1
    a.mov_imm16_d(0, 'd3')
    a.label('rm_lp')
    a.mov_dd('d3', 'd0')
    a.add_dd('d0', 'd0')

    a.mov_imm24_a('t_wall_a', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')  # va*2
    a.mov_imm24_a('t_vx', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd2')
    a.asr('d2'); a.asr('d2'); a.asr('d2'); a.asr('d2')
    a.mov_ld_abs24('v_cam_px', 'd0')
    a.sub_dd('d0', 'd2')
    a.add_imm8_d(51, 'd2')
    a.mov_st_abs24('d2', 'v_dl_x0')

    a.mov_imm24_a('t_vy', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd2')
    a.asr('d2'); a.asr('d2'); a.asr('d2'); a.asr('d2')
    a.mov_ld_abs24('v_cam_py', 'd0')
    a.sub_dd('d0', 'd2')
    a.add_imm8_d(24, 'd2')
    a.mov_st_abs24('d2', 'v_dl_y0')

    a.mov_dd('d3', 'd0')
    a.add_dd('d0', 'd0')
    a.mov_imm24_a('t_wall_b', 'a0')
    a.mov_ld_idx('d0', 'a0', 'd1')  # vb*2
    a.mov_imm24_a('t_vx', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd2')
    a.asr('d2'); a.asr('d2'); a.asr('d2'); a.asr('d2')
    a.mov_ld_abs24('v_cam_px', 'd0')
    a.sub_dd('d0', 'd2')
    a.add_imm8_d(51, 'd2')
    a.mov_st_abs24('d2', 'v_dl_x1')

    a.mov_imm24_a('t_vy', 'a0')
    a.mov_ld_idx('d1', 'a0', 'd2')
    a.asr('d2'); a.asr('d2'); a.asr('d2'); a.asr('d2')
    a.mov_ld_abs24('v_cam_py', 'd0')
    a.sub_dd('d0', 'd2')
    a.add_imm8_d(24, 'd2')
    a.mov_st_abs24('d2', 'v_dl_y1')

    # Bounding-box cull against [0..101] x [0..47]
    a.mov_ld_abs24('v_dl_x0', 'd0')
    a.mov_ld_abs24('v_dl_x1', 'd1')
    a.cmp_imm8_d(0, 'd0')
    a.bge('rm_cx1')
    a.cmp_imm8_d(0, 'd1')
    a.blt('rm_next')
    a.label('rm_cx1')
    a.cmp_imm8_d(102, 'd0')
    a.blt('rm_cy0')
    a.cmp_imm8_d(102, 'd1')
    a.bge('rm_next')
    a.label('rm_cy0')
    a.mov_ld_abs24('v_dl_y0', 'd0')
    a.mov_ld_abs24('v_dl_y1', 'd1')
    a.cmp_imm8_d(0, 'd0')
    a.bge('rm_cy1')
    a.cmp_imm8_d(0, 'd1')
    a.blt('rm_next')
    a.label('rm_cy1')
    a.cmp_imm8_d(48, 'd0')
    a.blt('rm_draw')
    a.cmp_imm8_d(48, 'd1')
    a.bge('rm_next')

    a.label('rm_draw')
    a.mov_st_abs24('d3', 'v_tmp1')
    a.jsr('draw_line')
    a.mov_ld_abs24('v_tmp1', 'd3')

    a.label('rm_next')
    a.add_imm8_d(1, 'd3')
    a.cmp_imm16_d(len(W), 'd3')
    a.bge('rm_done')
    a.jmp('rm_lp')
    a.label('rm_done')
    a.rts()

    # ================================================================
    # DRAW_HUD: CBM-style bottom 102x16 status bar (pages 6 and 7)
    # AMMO (0..20) | HEALTH (22..45) | FACE (47..55) | ARMOR (57..80) | KEY (82..101)
    # ================================================================
    a.label('draw_hud')
    # Top border line on page 6 (bit 0 = 0x01)
    a.mov_imm24_a('v_fb', 'a0')
    a.add_imm16_a(6 * 102, 'a0')
    a.mov_imm16_d(0x01, 'd0')
    a.mov_imm16_d(0, 'd1')
    a.label('hud_line_lp')
    a.movb_st_idx('d0', 'd1', 'a0')
    a.add_imm8_d(1, 'd1')
    a.cmp_imm8_d(102, 'd1')
    a.blt('hud_line_lp')

    # Blit pre-packed labels + '%' onto page 7 & page 6
    a.mov_imm24_a('t_hud_labels', 'a0')
    a.mov_imm24_a('v_fb', 'a1')
    a.add_imm16_a(7 * 102, 'a1')
    a.mov_imm16_d(0, 'd1')
    a.label('hud_lbl_lp')
    a.movbu_ld_idx('d1', 'a0', 'd0')
    a.movb_st_idx('d0', 'd1', 'a1')
    a.add_imm8_d(1, 'd1')
    a.cmp_imm8_d(102, 'd1')
    a.blt('hud_lbl_lp')

    # Vertical dividers at x = 21, 46, 56, 81 on pages 6 & 7
    a.mov_imm16_d(0xff, 'd0')
    for dx in (21, 46, 56, 81):
        a.mov_imm24_a('v_fb', 'a0')
        a.add_imm16_a(6 * 102 + dx, 'a0')
        a.movb_st_ind('d0', 'a0')
        a.add_imm16_a(102, 'a0')
        a.movb_st_ind('d0', 'a0')

    # '%' signs on page 6 at x=39 (HEALTH) and x=75 (ARMOR)
    a.mov_imm16_d(10, 'd0')
    a.mov_imm16_d(39, 'd1')
    a.mov_st_abs24('d1', 'v_hn_x')
    a.jsr('hud_digit')
    a.mov_imm16_d(10, 'd0')
    a.mov_imm16_d(75, 'd1')
    a.mov_st_abs24('d1', 'v_hn_x')
    a.jsr('hud_digit')

    # Bold 4x7 numbers on page 6: AMMO at x=3, HEALTH at x=23, ARMOR at x=59
    a.mov_ld_abs24('v_ammo', 'd0')
    a.mov_imm16_d(3, 'd1')
    a.jsr('hud_num3')

    a.mov_ld_abs24('v_hp', 'd0')
    a.mov_imm16_d(23, 'd1')
    a.jsr('hud_num3')

    a.mov_ld_abs24('v_armor', 'd0')
    a.mov_imm16_d(59, 'd1')
    a.jsr('hud_num3')

    # Doomguy 8x8 face at x=47..54, y=52..59 (page 6 << 4, page 7 >> 4)
    a.mov_imm16_d(0, 'd2')  # norm
    a.mov_ld_abs24('v_hp', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.bgt('hud_f_alive')
    a.mov_imm16_d(16, 'd2')  # dead
    a.bra('hud_f_draw')
    a.label('hud_f_alive')
    a.mov_ld_abs24('v_hurt_t', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.beq('hud_f_draw')
    a.mov_imm16_d(8, 'd2')  # hurt
    a.label('hud_f_draw')

    a.mov_imm24_a('t_faces', 'a0')
    a.add_da('d2', 'a0')
    a.mov_imm24_a('v_fb', 'a1')
    a.add_imm16_a(6 * 102 + 47, 'a1')
    a.mov_imm16_d(0, 'd1')
    a.label('hud_f_lp')
    a.movbu_ld_idx('d1', 'a0', 'd0')
    a.mov_dd('d0', 'd2')
    a.add_dd('d2', 'd2'); a.add_dd('d2', 'd2'); a.add_dd('d2', 'd2'); a.add_dd('d2', 'd2')
    a.and_imm16_d(0xf0, 'd2')
    a.movbu_ld_idx('d1', 'a1', 'd3')
    a.or_dd('d2', 'd3')
    a.movb_st_idx('d3', 'd1', 'a1')

    a.lsr('d0'); a.lsr('d0'); a.lsr('d0'); a.lsr('d0')
    a.mov_dd('d1', 'd2')
    a.add_imm8_d(102, 'd2')
    a.movbu_ld_idx('d2', 'a1', 'd3')
    a.or_dd('d0', 'd3')
    a.movb_st_idx('d3', 'd2', 'a1')

    a.add_imm8_d(1, 'd1')
    a.cmp_imm8_d(8, 'd1')
    a.blt('hud_f_lp')

    # Key icon (SPRITES_8X8[6]) at x=88..95, page 6 (above KEY label)
    a.mov_ld_abs24('v_haskey', 'd0')
    a.cmp_imm8_d(0, 'd0')
    a.beq('hud_done')
    a.mov_imm24_a('t_sprites', 'a0')
    a.add_imm8_a(6 * 8, 'a0')
    a.mov_imm24_a('v_fb', 'a1')
    a.add_imm16_a(6 * 102 + 88, 'a1')
    a.mov_imm16_d(0, 'd1')
    a.label('hud_key_lp')
    a.movbu_ld_idx('d1', 'a0', 'd0')
    a.add_dd('d0', 'd0')  # << 1 below top border line
    a.movbu_ld_idx('d1', 'a1', 'd2')
    a.or_dd('d2', 'd0')
    a.movb_st_idx('d0', 'd1', 'a1')
    a.add_imm8_d(1, 'd1')
    a.cmp_imm8_d(8, 'd1')
    a.blt('hud_key_lp')

    a.label('hud_done')
    a.rts()

    # HUD_NUM3: d0 = value (0..999), d1 = x on page 6 (4x7 bold digits, leading zero suppressed)
    a.label('hud_num3')
    a.mov_st_abs24('d1', 'v_hn_x')
    a.mov_imm16_d(0, 'd3')
    a.mov_st_abs24('d3', 'v_tmp1')  # non-zero seen flag
    # Hundreds
    a.mov_imm16_d(0, 'd2')
    a.mov_d_mdr('d2')
    a.mov_imm16_d(100, 'd2')
    a.divu('d2', 'd0')  # d0 = hundreds, MDR = rem
    a.mov_mdr_d('d3')
    a.mov_st_abs24('d3', 'v_hn_rem')
    a.cmp_imm8_d(0, 'd0')
    a.bne('hn_h_nz')
    a.mov_imm16_d(11, 'd0')  # space
    a.bra('hn_h_dr')
    a.label('hn_h_nz')
    a.mov_imm16_d(1, 'd3')
    a.mov_st_abs24('d3', 'v_tmp1')
    a.label('hn_h_dr')
    a.jsr('hud_digit')

    a.mov_ld_abs24('v_hn_x', 'd1')
    a.add_imm8_d(5, 'd1')
    a.mov_st_abs24('d1', 'v_hn_x')
    a.mov_ld_abs24('v_hn_rem', 'd0')
    a.mov_imm16_d(0, 'd2')
    a.mov_d_mdr('d2')
    a.mov_imm16_d(10, 'd2')
    a.divu('d2', 'd0')
    a.mov_mdr_d('d3')
    a.mov_st_abs24('d3', 'v_hn_rem')
    a.cmp_imm8_d(0, 'd0')
    a.bne('hn_t_dr')
    a.mov_ld_abs24('v_tmp1', 'd3')
    a.cmp_imm8_d(0, 'd3')
    a.bne('hn_t_dr')
    a.mov_imm16_d(11, 'd0')  # space
    a.label('hn_t_dr')
    a.jsr('hud_digit')

    a.mov_ld_abs24('v_hn_x', 'd1')
    a.add_imm8_d(5, 'd1')
    a.mov_st_abs24('d1', 'v_hn_x')
    a.mov_ld_abs24('v_hn_rem', 'd0')
    a.jsr('hud_digit')
    a.rts()

    # HUD_DIGIT: d0 = 0..11, ORs 4 bytes onto page 6 + v_hn_x
    a.label('hud_digit')
    a.add_dd('d0', 'd0')
    a.add_dd('d0', 'd0')  # d0 = digit * 4
    a.mov_imm24_a('t_digits', 'a0')
    a.add_da('d0', 'a0')

    a.mov_imm24_a('v_fb', 'a1')
    a.add_imm16_a(6 * 102, 'a1')
    a.mov_ld_abs24('v_hn_x', 'd1')
    a.add_da('d1', 'a1')

    for _ in range(4):
        a.movbu_ld_ind('a0', 'd0')
        a.movbu_ld_ind('a1', 'd1')
        a.or_dd('d1', 'd0')
        a.movb_st_ind('d0', 'a1')
        a.add_imm8_a(1, 'a0'); a.add_imm8_a(1, 'a1')
    a.rts()

    # ================================================================
    # READ-ONLY TABLES (2-byte aligned!)
    # ================================================================
    a.align(2)
    a.label('t_sin')
    for i in range(256):
        a.emit16(round(math.sin(i * 2 * math.pi / 256) * 256))

    a.label('t_cos')
    for i in range(256):
        a.emit16(round(math.cos(i * 2 * math.pi / 256) * 256))

    a.label('t_vx')
    for x, _ in vs:
        a.emit16(x * 16)

    a.label('t_vy')
    for _, y in vs:
        a.emit16(y * 16)

    a.label('t_sec_w0')
    for s in S:
        a.emit16(s['w0'])

    a.label('t_sec_w1')
    for s in S:
        a.emit16(s['w1'])

    a.label('t_sec_f')
    for s in S:
        a.emit16(s['f'])

    a.label('t_sec_c')
    for s in S:
        a.emit16(s['c'])

    a.label('t_sec_k')
    for s in S:
        a.emit16(s['k'])

    a.label('t_wall_a')
    for w in W:
        a.emit16(w['a'] * 2)

    a.label('t_wall_b')
    for w in W:
        a.emit16(w['b'] * 2)

    a.label('t_wall_nb')
    for w in W:
        a.emit16(w['n'])

    a.label('t_wall_pat')
    # CBM-style wall patterns: sun-facing = solid (0xff), door = barred (0x44), else outline-only (0x00)
    for w in W:
        if w['t'] == 3:  # DOOR
            pat = 0x44
        elif w['nx'] > 0.3:  # Sun-facing
            pat = 0xff
        else:
            pat = 0x00
        a.emit16(pat)

    a.label('t_things_init')
    for t, x, y in THINGS:
        hp = 100 if t == 3 else (40 if t == 1 else (30 if t == 2 else 20))
        sec = level.where(x, y)
        a.emit16(x * 16)
        a.emit16(y * 16)
        a.emit16(S[sec]['f'])
        a.emit16(t)
        a.emit16(hp)
        a.emit16(0)
        a.emit16(0)
        a.emit16(sec)

    a.label('t_top_mask')
    for i in range(8):
        a.emit8((0xff << i) & 0xff)

    a.label('t_bot_mask')
    for i in range(8):
        a.emit8(0xff >> (7 - i))

    a.label('t_bit')
    for i in range(8):
        a.emit8(1 << i)

    a.align(2)
    a.label('t_row_off')
    for y in range(48):
        a.emit16((y >> 3) * 102)

    a.label('t_row_bit')
    for y in range(48):
        a.emit8(1 << (y & 7))

    a.label('t_sprites')
    for tid in range(9):
        for b in SPRITES_8X8[tid]:
            a.emit8(b)

    a.label('t_gun')
    for col in GUN_COLS:
        a.emit16(col)

    a.label('t_gun_flash')
    for col in GUN_FLASH:
        a.emit8(col)

    a.label('t_faces')
    for name in ('norm', 'hurt', 'dead'):
        for b in FACES_8X8[name]:
            a.emit8(b)

    a.label('t_hud_labels')
    lbl_row = [0] * 102
    for text, x0 in (('AMMO', 3), ('HEALTH', 23), ('ARMOR', 59), ('KEY', 86)):
        x = x0
        for ch in text:
            for b in FONT_3X5[ch]:
                lbl_row[x] = (b << 3) & 0xff
                x += 1
            x += 1
    for b in lbl_row:
        a.emit8(b)

    a.label('t_digits')
    for glyph in BIG_DIGITS_4X7:
        for b in glyph:
            a.emit8((b << 1) & 0xff)

    # ================================================================
    # RAM VARIABLES (2-byte aligned!)
    # ================================================================
    a.align(2)
    var_names = [
        'v_px', 'v_py', 'v_pa', 'v_psec', 'v_pz',
        'v_hp', 'v_ammo', 'v_armor', 'v_haskey', 'v_fire_t', 'v_hurt_t',
        'v_automap', 'v_gameover', 'v_won', 'v_tick',
        'v_keys', 'v_prev_keys', 'v_new_keys',
        'v_nx', 'v_ny', 'v_tm_w1', 'v_tm_wi', 'v_tm_nb',
        'v_pis_w1', 'v_pis_x', 'v_pis_y', 'v_pis_ax', 'v_pis_ay', 'v_pis_p1l', 'v_pis_p1h',
        'v_tmp1', 'v_tmp2',
        'v_arg_x', 'v_arg_y0', 'v_arg_y1', 'v_arg_pat', 'v_vl_p1', 'v_vl_off',
        'v_cam_cos', 'v_cam_sin', 'v_cam_px', 'v_cam_py',
        'v_tdx', 'v_tdy', 'v_ttx', 'v_ttz',
        'v_pq_head', 'v_pq_tail', 'v_cur_sec', 'v_win_x0', 'v_win_x1',
        'v_w_idx', 'v_w_end', 'v_dw_vb2',
        'v_tx1', 'v_tz1', 'v_tx2', 'v_tz2', 'v_sx1', 'v_sx2', 'v_x0', 'v_x1',
        'v_dh_c', 'v_dh_f', 'v_dh_nc', 'v_dh_nf',
        'v_yc1', 'v_yc2', 'v_yf1', 'v_yf2', 'v_nyc1', 'v_nyc2', 'v_nyf1', 'v_nyf2',
        'v_nb_sec', 'v_w_pat', 'v_dx_span', 'v_col_x', 'v_yt', 'v_yb',
        'v_tnum', 'v_ly_y1',
        'v_yc', 'v_yc_sq', 'v_yc_sr', 'v_yc_err', 'v_yc_dir',
        'v_yf', 'v_yf_sq', 'v_yf_sr', 'v_yf_err', 'v_yf_dir',
        'v_nyc', 'v_nyc_sq', 'v_nyc_sr', 'v_nyc_err', 'v_nyc_dir',
        'v_nyf', 'v_nyf_sq', 'v_nyf_sr', 'v_nyf_err', 'v_nyf_dir',
        'v_tz', 'v_tz_sq', 'v_tz_sr', 'v_tz_err', 'v_tz_dir',
        'v_ds_cnt', 'v_ds_sx', 'v_ds_sz', 'v_ds_x0', 'v_ds_x1', 'v_ds_y0', 'v_ds_type',
        'v_dl_x0', 'v_dl_y0', 'v_dl_x1', 'v_dl_y1', 'v_dl_dx', 'v_dl_dy', 'v_dl_sx', 'v_dl_sy', 'v_dl_err',
        'v_hn_x', 'v_hn_rem',
    ]
    for vn in var_names:
        a.label(vn)
        a.emit16(0)

    # 24-bit pointer var
    a.label('v_ds_ptr')
    a.emit32(0)

    a.label('v_sec_f')
    a.bytes(bytes(len(S) * 2))
    a.label('v_sec_c')
    a.bytes(bytes(len(S) * 2))
    a.label('v_door_st')
    a.bytes(bytes(len(S) * 2))
    a.label('v_sec_seen')
    a.bytes(bytes(len(S) * 2))
    a.label('v_vx_stamp')
    a.bytes(bytes(len(vs) * 2))
    a.label('v_vx_tx')
    a.bytes(bytes(len(vs) * 2))
    a.label('v_vx_tz')
    a.bytes(bytes(len(vs) * 2))
    a.label('v_things')
    a.bytes(bytes(len(THINGS) * 16))
    a.label('v_pq')
    a.bytes(bytes(64 * 8))
    a.label('v_ytop')
    a.bytes(bytes(102))
    a.label('v_ybot')
    a.bytes(bytes(102))
    a.align(2)
    a.label('v_zbuf')
    a.bytes(bytes(102 * 2))
    a.label('v_fb')
    a.bytes(bytes(816))

    exf = a.build_exf('start')
    with open('doom.exf', 'wb') as f:
        f.write(exf)
    with open('doom.lbl', 'w') as f:
        for k, v in sorted(a.labels.items(), key=lambda x: x[1]):
            f.write(f'{v:06x} {k}\n')
    print(f'Built doom.exf: {len(exf)} bytes (load=0x{a.org:06x}, entry=0x{a.labels["start"]:06x})')


if __name__ == '__main__':
    build()
