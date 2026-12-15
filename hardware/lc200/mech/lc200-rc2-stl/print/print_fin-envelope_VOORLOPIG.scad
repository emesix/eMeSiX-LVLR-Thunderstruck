// VOORLOPIG fin envelope dummy (HW-014 §4): hold it under the power board below Q101/Q102, check the air gap
difference() { cube([20.4, 13.799999999999997, 9.3]); translate([10.2, 6.899999999999999, 8.9]) linear_extrude(1) text("FIN", size=3, halign="center", valign="center");
}
