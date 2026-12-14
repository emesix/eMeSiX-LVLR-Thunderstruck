// LC200 RC2 stack concept (HW-012 board-to-board, HW-013 banana towers + bridge). CONCEPT, not a manufacturing model.
// Boards are plain plates; the real outlines come from KiCad. Coordinates: board (x across, y along), z up from the
// heatsink. Constants mirror stack_study.py / config_modes.py (tests/test_mech_concepts.py keeps them in step).
// Render: openscad -o out.png --viewall --autocenter -D 'MODE="bypass"' lc200-rc2-stack-concept.scad
MODE = "bypass";      // "load" (no bridge) or "bypass" (bridge on A-B)
SHOW_B2B = true;      // HW-012: 2x7 + 2x6 bottom-entry pin columns
SHOW_LID = true;

BOARD_W = 50.0; BOARD_L = 82.5; PCB = 1.6;
Z_PWR = 27.3;         // power board bottom: profile 15 + 12.3 (bracket v5)
GAP = 20.0;           // board gap = brass M6 tower (Vincent 14-12)
Z_CTRL = Z_PWR + PCB + GAP;
LID = 70.0;
BARRIER_Y = 37.0; BARRIER_GAP = 4.0;  // controller: SYS side y < BARRIER_Y
TOWER_AF = 10.0; COLLAR_D = 12.0; COLLAR_H = 5.0;  // VERIFY / ASSUME (O-21)
BRIDGE_PITCH = 19.05; // VERIFY on the bridge in hand
A = [32.5, 24.5];
B = [32.5 + 4.5 / norm([4.5, 15.5]) * BRIDGE_PITCH, 24.5 + 15.5 / norm([4.5, 15.5]) * BRIDGE_PITCH];
L = [25.0, 73.0];
PX = 4.0; Y_BODY0 = 11.25;  // board -> pair coordinates

module at(p) translate([p[0], p[1], 0]) children();

// heatsink-side parts in pair coordinates, shifted to board coordinates
translate([PX, Y_BODY0, 0]) {
  color("gold") for (cx = [13.5, 28.5]) translate([cx - 7.5, 0, 0]) cube([15, 60, 15]);
  color("lightgrey", 0.8) import("../lc200-rc2-bracket/lc200-rc2_frame.stl");
}
// power board
color("green") translate([0, 0, Z_PWR]) cube([BOARD_W, BOARD_L, PCB]);
// controller with collar holes, SYS side blue, cell side green
module ctrl(y0, y1) intersection() {
  translate([0, 0, Z_CTRL]) difference() {
    cube([BOARD_W, BOARD_L, PCB]);
    for (t = [A, B, L]) at(t) translate([0, 0, -1]) cylinder(d = COLLAR_D + 1, h = PCB + 2, $fn = 40);
  }
  translate([-1, y0, 0]) cube([BOARD_W + 2, y1 - y0, 100]);
}
color("royalblue", 0.6) ctrl(0, BARRIER_Y - BARRIER_GAP / 2);
color("darkgreen", 0.6) ctrl(BARRIER_Y + BARRIER_GAP / 2, BOARD_L);
// towers A (PWR_A), B (PWR_B), L (RES_LO) with socket collars
for (t = [A, B, L]) at(t) {
  color("goldenrod") translate([0, 0, Z_PWR + PCB]) cylinder(d = TOWER_AF / cos(30), h = GAP, $fn = 6);
  color("red") translate([0, 0, Z_CTRL]) cylinder(d = COLLAR_D, h = PCB + COLLAR_H, $fn = 32);
}
// bridge A-B (shape from the photo, ASSUME): bar 9 x 6, stacking stem d 8 x 22
if (MODE == "bypass") {
  d = B - A;
  color("black") translate([A[0], A[1], Z_CTRL + PCB + COLLAR_H]) rotate([0, 0, atan2(d[1], d[0])]) {
    translate([-5, -4.5, 0]) cube([norm(d) + 10, 9, 6]);
    translate([0, 0, 6]) cylinder(d = 8, h = 22, $fn = 24);
  }
}
// HW-012 pin columns: TSW-1xx-20 (body 2.54, post 25.91) into BCS sockets on the controller (7.37)
module column(n, p) {
  color("black") translate([p[0] - 1.27, p[1] - 1.27, Z_PWR + PCB]) cube([5.08, n * 2.54, 2.54]);
  color("orange") for (r = [0, 1]) for (i = [0 : n - 1])
    translate([p[0] + r * 2.54 - 0.32, p[1] + i * 2.54 - 0.32, Z_PWR]) cube([0.64, 0.64, PCB + 2.54 + 25.91]);
  color("dimgray") translate([p[0] - 1.77, p[1] - 1.77, Z_CTRL + PCB]) cube([6.08, n * 2.54 + 1, 7.37]);
}
if (SHOW_B2B) { column(7, [2.5, 42.0]); column(6, [9.25, 44.5]); }
// lid as patch panel
if (SHOW_LID) color("skyblue", 0.35) translate([-8, -8, LID]) difference() {
  cube([BOARD_W + 16, BOARD_L + 16, 0.8]);
  for (t = [A, B, L]) translate([t[0] + 8, t[1] + 8, -1]) cylinder(d = COLLAR_D + 2, h = 3, $fn = 32);
}
