// VOORLOPIG banana set (O-21 not chosen): 3 socket collars, bridge bar with pins (pins up), stacking stem
translate([0, 0, 0]) difference() { cylinder(d=12.0, h=6.6, $fn=64); translate([0,0,-1]) cylinder(d=4.2, h=10, $fn=32); }
translate([16, 0, 0]) difference() { cylinder(d=12.0, h=6.6, $fn=64); translate([0,0,-1]) cylinder(d=4.2, h=10, $fn=32); }
translate([32, 0, 0]) difference() { cylinder(d=12.0, h=6.6, $fn=64); translate([0,0,-1]) cylinder(d=4.2, h=10, $fn=32); }
translate([0, 20, 0]) difference() { union() { hull() { translate([-4.5, -4.5, 0]) cube([9, 9, 6]); translate([-4.5, 14.55, 0]) cube([9, 9, 6]); }
  for (y = [0, 19.05]) translate([0, y, 6]) cylinder(d=4, h=4, $fn=32); }
  translate([0, 0, -1]) cylinder(d=4.2, h=4.5, $fn=32);  // stem socket on the top face (on the bed)
  translate([0, 9.525, -0.01]) rotate(90) translate([0, 0, 0]) mirror([1,0,0]) linear_extrude(1) text("VOORLOPIG", size=2.6, halign="center", valign="center"); }
translate([20, 20, 0]) { cylinder(d=8, h=22, $fn=48); translate([0,0,22]) cylinder(d=3.8, h=3.4, $fn=32); }  // stem
