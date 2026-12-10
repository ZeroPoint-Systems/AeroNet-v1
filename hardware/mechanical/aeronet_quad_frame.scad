// Parametric OpenSCAD X-Quadrotor Research Airframe (AeroNet x500-class)
// All dimensions in millimetres (mm). Designed for 220 mm motor-to-centre radius.

arm_length = 220;
arm_width = 18;
arm_thick = 5;
plate_len = 160;
plate_wid = 130;
plate_thick = 3;
skid_height = 95;
prop_radius = 105;

module arm(angle_deg) {
    rotate([0, 0, angle_deg])
    translate([arm_length/2, 0, 0])
    cube([arm_length, arm_width, arm_thick], center = true);
    rotate([0, 0, angle_deg])
    translate([arm_length, 0, 14])
    cylinder(h = 24, r = 16, center = true, $fn = 32);
    rotate([0, 0, angle_deg])
    translate([arm_length, 0, 29])
    %cylinder(h = 3, r = prop_radius, center = true, $fn = 48);
}

// Top & bottom carbon-fibre plates
translate([0, 0, 18]) cube([plate_len, plate_wid, plate_thick], center = true);
translate([0, 0, -10]) cube([plate_len, plate_wid, plate_thick], center = true);

// 4 X-configuration arms + motor bells + prop discs
for (ang = [45, 135, 225, 315]) {
    arm(ang);
}

// Landing gear skids
for (side = [-1, 1]) {
    translate([0, side * 95, -skid_height])
    rotate([0, 90, 0])
    cylinder(h = 220, r = 6, center = true, $fn = 24);
}
