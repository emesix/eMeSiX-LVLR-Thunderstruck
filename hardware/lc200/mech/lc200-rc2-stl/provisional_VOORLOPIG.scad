// VOORLOPIG: not yet chosen parts, sizes ASSUME (HW-013 §10). Replace with the bought parts.
translate([43.0, 52.5, 0]) {
  translate([0, 0, 28.900000000000002]) difference() { cylinder(d=11.547, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=5, h=30, $fn=24); }
  translate([0, 0, 24.0]) cylinder(d=10.5, h=3.3, $fn=32);
  translate([0, 0, 48.900000000000006]) difference() { cylinder(d=12.0, h=6.6, $fn=48); translate([0,0,2]) cylinder(d=4, h=10, $fn=24); }
  translate([0, 0, 55.50000000000001]) linear_extrude(0.6) text("A", size=5, halign="center", valign="center");
}
translate([43.0, 33.45, 0]) {
  translate([0, 0, 28.900000000000002]) difference() { cylinder(d=11.547, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=5, h=30, $fn=24); }
  translate([0, 0, 24.0]) cylinder(d=10.5, h=3.3, $fn=32);
  translate([0, 0, 48.900000000000006]) difference() { cylinder(d=12.0, h=6.6, $fn=48); translate([0,0,2]) cylinder(d=4, h=10, $fn=24); }
  translate([0, 0, 55.50000000000001]) linear_extrude(0.6) text("B", size=5, halign="center", valign="center");
}
translate([25.0, 6.0, 0]) {
  translate([0, 0, 28.900000000000002]) difference() { cylinder(d=11.547, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=5, h=30, $fn=24); }
  translate([0, 0, 24.0]) cylinder(d=10.5, h=3.3, $fn=32);
  translate([0, 0, 48.900000000000006]) difference() { cylinder(d=12.0, h=6.6, $fn=48); translate([0,0,2]) cylinder(d=4, h=10, $fn=24); }
  translate([0, 0, 55.50000000000001]) linear_extrude(0.6) text("L", size=5, halign="center", valign="center");
}
// bridge on A-B (shape after Vincent's photo, ASSUME): bar 9 x 6, stacking stem d 8 x 22, pins d 4
hull() { translate([43.0, 52.5, 58.50000000000001]) cube([9, 9, 6], center=true); translate([43.0, 33.45, 58.50000000000001]) cube([9, 9, 6], center=true); }
translate([43.0, 52.5, 61.50000000000001]) cylinder(d=8, h=22, $fn=32);
translate([43.0, 52.5, 51.50000000000001]) cylinder(d=4, h=4, $fn=24);
translate([43.0, 33.45, 51.50000000000001]) cylinder(d=4, h=4, $fn=24);
// HW-012: TSW-1xx-20 (body 2.54, post 25.91, tail 3) on the power board, BCS-1xx-PE-BE bodies (7.37) on top
translate([1.13, 23.990000000000002, 28.900000000000002]) cube([5.08, 17.78, 2.54]);
translate([0.6299999999999999, 23.490000000000002, 50.50000000000001]) cube([6.08, 18.78, 7.37]);
translate([2.08, 40.18, 24.3]) cube([0.64, 0.64, 33.05]);
translate([2.08, 37.64, 24.3]) cube([0.64, 0.64, 33.05]);
translate([2.08, 35.1, 24.3]) cube([0.64, 0.64, 33.05]);
translate([2.08, 32.56, 24.3]) cube([0.64, 0.64, 33.05]);
translate([2.08, 30.020000000000003, 24.3]) cube([0.64, 0.64, 33.05]);
translate([2.08, 27.479999999999997, 24.3]) cube([0.64, 0.64, 33.05]);
translate([2.08, 24.939999999999998, 24.3]) cube([0.64, 0.64, 33.05]);
translate([4.619999999999999, 40.18, 24.3]) cube([0.64, 0.64, 33.05]);
translate([4.619999999999999, 37.64, 24.3]) cube([0.64, 0.64, 33.05]);
translate([4.619999999999999, 35.1, 24.3]) cube([0.64, 0.64, 33.05]);
translate([4.619999999999999, 32.56, 24.3]) cube([0.64, 0.64, 33.05]);
translate([4.619999999999999, 30.020000000000003, 24.3]) cube([0.64, 0.64, 33.05]);
translate([4.619999999999999, 27.479999999999997, 24.3]) cube([0.64, 0.64, 33.05]);
translate([4.619999999999999, 24.939999999999998, 24.3]) cube([0.64, 0.64, 33.05]);
translate([7.33, 24.03, 28.900000000000002]) cube([5.08, 15.24, 2.54]);
translate([6.83, 23.53, 50.50000000000001]) cube([6.08, 16.240000000000002, 7.37]);
translate([8.28, 37.68, 24.3]) cube([0.64, 0.64, 33.05]);
translate([8.28, 35.14, 24.3]) cube([0.64, 0.64, 33.05]);
translate([8.28, 32.6, 24.3]) cube([0.64, 0.64, 33.05]);
translate([8.28, 30.060000000000002, 24.3]) cube([0.64, 0.64, 33.05]);
translate([8.28, 27.520000000000003, 24.3]) cube([0.64, 0.64, 33.05]);
translate([8.28, 24.979999999999997, 24.3]) cube([0.64, 0.64, 33.05]);
translate([10.82, 37.68, 24.3]) cube([0.64, 0.64, 33.05]);
translate([10.82, 35.14, 24.3]) cube([0.64, 0.64, 33.05]);
translate([10.82, 32.6, 24.3]) cube([0.64, 0.64, 33.05]);
translate([10.82, 30.060000000000002, 24.3]) cube([0.64, 0.64, 33.05]);
translate([10.82, 27.520000000000003, 24.3]) cube([0.64, 0.64, 33.05]);
translate([10.82, 24.979999999999997, 24.3]) cube([0.64, 0.64, 33.05]);
// VOORLOPIG bodies for parts without a KiCad 3D model (courtyard x ASSUME height)
translate([21.75, 34.45, 28.900000000000002]) cube([11.89, 7.09, 3.0]);  // RS101
translate([14.01, 39.47, 50.50000000000001]) cube([6.69, 12.09, 12.0]);  // PS401
translate([11.04, 68.66, 50.50000000000001]) cube([27.92, 13.59, 10.0]);  // J303
