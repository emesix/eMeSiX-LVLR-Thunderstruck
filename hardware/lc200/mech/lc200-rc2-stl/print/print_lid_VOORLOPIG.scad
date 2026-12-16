// VOORLOPIG lid as patch panel at the housing height, holes over the three sockets (HW-013 §8)
translate([0, 0, -70.0]) difference() { translate([-3, -3, 70.0]) cube([56.0, 88.5, 2]);
  translate([43.0, 52.5, 69.0]) cylinder(d=14.0, h=4, $fn=48);
  translate([43.0, 33.45, 69.0]) cylinder(d=14.0, h=4, $fn=48);
  translate([25.0, 6.0, 69.0]) cylinder(d=14.0, h=4, $fn=48);
}
