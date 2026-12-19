// SPDX-License-Identifier: GPL-3.0-or-later
#![forbid(unsafe_code)]

use sigmaos_systemd::UnitFile;

#[test]
fn unit_file_builds_and_renders_sections() {
    // Arrange
    let mut unit = UnitFile::new();

    // Act
    unit.unit("Description", "SigmaOS Test").expect("unit");
    unit.service("ExecStart", "/bin/true").expect("service");
    let bad = unit.set("BogusSection", "Key", "Val");

    // Assert
    assert!(bad.is_err());
    let rendered = unit.render("sigma-test.service").expect("render unit");
    assert!(rendered.contains("Description = SigmaOS Test") || rendered.contains("SigmaOS Test"));
}
