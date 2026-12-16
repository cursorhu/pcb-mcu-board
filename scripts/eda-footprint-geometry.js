const output = [];
for (const part of __CLI__.args.parts) {
  const geometry = await eda.lib_Footprint.getGeometry(part.footprint.uuid, part.footprint.libraryUuid);
  output.push({lcsc:part.otherProperty['Supplier Part'],name:part.name,geometry});
}
return output;
