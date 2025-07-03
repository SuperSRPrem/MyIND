import os

# Open all _490.svg files in default browser (Edge, if it's default)
for filename in os.listdir("."):
    if filename.endswith(".svg"):
        full_path = os.path.abspath(filename)
        print(f"🌐 Opening: {full_path}")
        os.startfile(full_path)  # This opens it like double-clicking

'''import os
import xml.etree.ElementTree as ET

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
ET.register_namespace('', SVG_NAMESPACE)

def normalize_and_rename_svg(file_path):
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()

        # If root is not <svg>, wrap it in a proper <svg> element
        if root.tag != f"{{{SVG_NAMESPACE}}}svg":
            new_root = ET.Element("svg", {
                "xmlns": SVG_NAMESPACE,
                "viewBox": "0 0 512 512",
                "width": "512",
                "height": "512"
            })
            new_root.extend(root.findall("./*"))
            tree._setroot(new_root)

        # Save with "_490" removed
        new_filename = file_path.replace("_490.svg", ".svg")
        tree.write(new_filename, encoding="utf-8", xml_declaration=True)
        print(f"✅ Normalized: {new_filename}")

        # Delete original _490.svg file
        os.remove(file_path)
        print(f"🗑️ Removed original: {file_path}")

    except Exception as e:
        print(f"❌ Error processing {file_path}: {e}")

# Process directory
for filename in os.listdir("."):
    if filename.endswith(".svg"):
        if filename.endswith("_490.svg"):
            normalize_and_rename_svg(filename)
        else:
            # Remove non-_490.svg files
            os.remove(filename)
            print(f"🧹 Deleted non-490 SVG: {filename}")
'''