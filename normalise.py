import os
import xml.etree.ElementTree as ET

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
ET.register_namespace('', SVG_NAMESPACE)

# Your black pin path goes here 👇👇👇
PIN_PATH_D = "M 254.00 512.00  L 258.00 512.00 C 291.43 482.13 321.71 445.67 345.13 416.08 C 368.55 386.50 389.01 355.73 405.57 327.23 C 422.13 298.73 431.63 272.17 442.76 237.75 C 453.88 203.33 445.17 151.03 434.29 122.70 C 423.40 94.36 399.26 57.27 367.70 35.30 C 336.13 13.33 314.27 8.06 273.00 0.00 L 245.00 0.00 C 200.57 5.31 177.56 13.38 145.75 35.61 C 113.95 57.83 87.12 94.07 76.39 123.25 C 65.66 152.43 59.61 202.30 69.41 237.25 C 79.21 272.20 91.46 299.59 108.20 328.75 C 124.94 357.91 143.60 386.86 167.74 416.25 C 191.87 445.63 218.55 480.95 254.00 512.00 M 240.00 26.00  C 261.48 22.34 284.15 28.84 302.25 32.80 C 320.35 36.76 336.15 45.58 351.30 55.71 C 366.46 65.85 387.62 85.60 397.71 101.30 C 407.80 117.00 414.97 132.25 420.57 149.77 C 426.18 167.28 427.93 195.46 426.07 216.07 C 424.22 236.69 417.53 255.19 410.81 271.25 C 404.09 287.32 389.32 305.68 372.25 322.25 C 355.17 338.81 342.22 347.09 324.75 354.76 C 307.29 362.42 292.96 365.89 271.25 368.59 C 249.55 371.30 226.11 366.98 208.75 362.20 C 191.40 357.42 175.99 350.47 160.25 340.61 C 144.50 330.75 125.50 309.49 114.61 294.25 C 103.72 279.00 96.07 263.02 90.09 244.90 C 84.12 226.78 84.20 199.21 85.77 177.77 C 87.34 156.33 93.88 139.48 101.13 123.08 C 108.38 106.68 121.27 89.13 138.75 72.75 C 156.23 56.37 168.91 47.92 186.25 40.24 C 203.59 32.56 218.38 29.68 240.00 26.00 Z".strip()

TRANSFORM = "translate(256,256) scale(0.45) translate(-256,-400)"

def transform_svg(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()

    # Backup existing elements
    original_elements = list(root)
    root.clear()

    # Create and add pin group
    pin_group = ET.Element("g", {
        "fill": "#000000",
        "fill-opacity": "0.98",
        "stroke": "None"
    })
    pin_path = ET.Element("path", {"d": PIN_PATH_D})
    pin_group.append(pin_path)
    root.append(pin_group)

    # Wrap the original elements in a transform group
    transform_group = ET.Element("g", {"transform": TRANSFORM})
    for element in original_elements:
        transform_group.append(element)
    root.append(transform_group)

    # Save over original file
    base, ext = os.path.splitext(file_path)
    output_path = f"{base}_490{ext}"
    tree.write(output_path, encoding="utf-8", xml_declaration=True)

    print(f"✔️ Updated: {file_path}")

# Apply to all .svg files in current directory
for filename in os.listdir("."):
    if filename.endswith(".svg"):
        transform_svg(filename)
