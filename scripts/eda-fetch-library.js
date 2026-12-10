const ids = __CLI__.args.ids;
const parts = await eda.lib_Device.getByLcscIds(ids);
for (const id of ids) {
  if (parts.some(part => part.otherProperty?.['Supplier Part'] === id)) continue;
  const retry = await eda.lib_Device.getByLcscIds([id]);
  parts.push(...retry.filter(part => part.otherProperty?.['Supplier Part'] === id));
}
const missing = ids.filter(id => !parts.some(part => part.otherProperty?.['Supplier Part'] === id));
if (missing.length) throw new Error(`Missing exact supplier devices: ${missing.join(', ')}`);
return parts;
