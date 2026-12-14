// M3 x 20 hex standoffs F/F between power board and controller at H1..H4 (ASSUME)
translate([8.0, 72.25, 28.900000000000002]) difference() { cylinder(d=6.351, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=22.000000000000004, $fn=24); }
translate([8.0, 10.25, 28.900000000000002]) difference() { cylinder(d=6.351, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=22.000000000000004, $fn=24); }
translate([42.0, 72.25, 28.900000000000002]) difference() { cylinder(d=6.351, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=22.000000000000004, $fn=24); }
translate([42.0, 10.25, 28.900000000000002]) difference() { cylinder(d=6.351, h=20.000000000000004, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=22.000000000000004, $fn=24); }
