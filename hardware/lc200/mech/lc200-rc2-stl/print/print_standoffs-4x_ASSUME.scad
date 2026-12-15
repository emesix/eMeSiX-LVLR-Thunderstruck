// 4x M3 standoff dummy 5.5 AF x 20, bore 3.2 (ASSUME; a bought M3 x 20 F/F standoff is better)
translate([0, 0, 0]) difference() { cylinder(d=6.351, h=10.000000000000005, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=12.000000000000005, $fn=24); }
translate([10, 0, 0]) difference() { cylinder(d=6.351, h=10.000000000000005, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=12.000000000000005, $fn=24); }
translate([20, 0, 0]) difference() { cylinder(d=6.351, h=10.000000000000005, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=12.000000000000005, $fn=24); }
translate([30, 0, 0]) difference() { cylinder(d=6.351, h=10.000000000000005, $fn=6); translate([0,0,-1]) cylinder(d=3.2, h=12.000000000000005, $fn=24); }
