// LC200 rev. A RC1 keep-out volumes (PROPOSED) and ASSUME bodies for parts without a 3D model.
Z = 1.51;
union() {
  translate([8.0, 69.5, -6.0]) cylinder(d=13.0, h=15.51, $fn=48);
  translate([41.0, 10.0, -6.0]) cylinder(d=13.0, h=15.51, $fn=48);
  translate([18.5, 73.0, -4.0]) cylinder(d=7.0, h=8.51, $fn=48);
  translate([4.8, 15.5, -4.0]) cylinder(d=7.0, h=8.51, $fn=48);
  translate([23.5, 67.5, -4.0]) cylinder(d=7.0, h=8.51, $fn=48);
  translate([4.8, 7.0, -4.0]) cylinder(d=7.0, h=8.51, $fn=48);
  translate([17.5, 56.27, -6.0]) cylinder(d=6.0, h=6.0, $fn=48);
  translate([32.5, 56.27, -6.0]) cylinder(d=6.0, h=6.0, $fn=48);
  translate([26.3, 74.01, Z]) cube([6.6, 12.0, 12.0]);
  translate([15.1, 22.5, Z]) cube([11.8, 7.0, 3.0]);
  translate([29.6, 83.81, -3.0]) cylinder(d=1.0, h=3.0, $fn=12);
  translate([29.6, 81.27, -3.0]) cylinder(d=1.0, h=3.0, $fn=12);
  translate([29.6, 78.73, -3.0]) cylinder(d=1.0, h=3.0, $fn=12);
  translate([29.6, 76.19, -3.0]) cylinder(d=1.0, h=3.0, $fn=12);
  translate([9.6, 7.4, -0.5]) cube([10.8, 9.2, 0.5]);
  translate([21.6, 7.4, -0.5]) cube([10.8, 9.2, 0.5]);
}
