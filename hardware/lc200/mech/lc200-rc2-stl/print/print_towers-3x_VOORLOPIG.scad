// VOORLOPIG: 3x tower dummy, M6 hex 10 AF x 20 (REQ length), bore 6.4: clamp with M6 threaded rod
translate([0, 0, 0]) difference() { difference() { cylinder(d=11.547, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=6.4, h=22.000000000000004, $fn=24); } translate([0, 0, 19.600000000000005]) linear_extrude(1) text("V", size=3, halign="center", valign="center");
}
translate([15, 0, 0]) difference() { difference() { cylinder(d=11.547, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=6.4, h=22.000000000000004, $fn=24); } translate([0, 0, 19.600000000000005]) linear_extrude(1) text("V", size=3, halign="center", valign="center");
}
translate([30, 0, 0]) difference() { difference() { cylinder(d=11.547, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=6.4, h=22.000000000000004, $fn=24); } translate([0, 0, 19.600000000000005]) linear_extrude(1) text("V", size=3, halign="center", valign="center");
}
