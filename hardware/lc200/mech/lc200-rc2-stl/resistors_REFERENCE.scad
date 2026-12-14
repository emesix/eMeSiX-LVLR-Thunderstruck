// Resistor pair, REFERENCE geometry from measured dimensions (mech_rev_a); wire routing ASSUME.
multmatrix([[1,0,0,4.0],[0,-1,0,71.25],[0,0,1,0],[0,0,0,1]]) {
  translate([6.0, 0, 0]) cube([15.0, 60.0, 15.0]);
  translate([21.0, 0, 0]) cube([15.0, 60.0, 15.0]);
  translate([0, 0, 0]) cube([6.0, 60.0, 1.75]);
  translate([36.0, 0, 0]) cube([6.0, 60.0, 1.75]);
}
hull() { translate([17.5, 71.25, 7.5]) sphere(d=3.5, $fn=16); translate([17.5, 78.5, 7.5]) sphere(d=3.5, $fn=16); }
translate([17.5, 78.5, 7.5]) cylinder(d=3.5, h=19.8, $fn=16);
hull() { translate([32.5, 71.25, 7.5]) sphere(d=3.5, $fn=16); translate([32.5, 78.5, 7.5]) sphere(d=3.5, $fn=16); }
translate([32.5, 78.5, 7.5]) cylinder(d=3.5, h=19.8, $fn=16);
hull() { translate([17.5, 11.25, 7.5]) sphere(d=3.5, $fn=16); translate([15.75, 4.0, 7.5]) sphere(d=3.5, $fn=16); }
translate([15.75, 4.0, 7.5]) cylinder(d=3.5, h=19.8, $fn=16);
hull() { translate([32.5, 11.25, 7.5]) sphere(d=3.5, $fn=16); translate([34.25, 4.0, 7.5]) sphere(d=3.5, $fn=16); }
translate([34.25, 4.0, 7.5]) cylinder(d=3.5, h=19.8, $fn=16);
