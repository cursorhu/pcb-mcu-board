const output = [];
for (const keyword of __CLI__.args.keywords) {
  output.push({keyword, parts:await eda.lib_Device.search(keyword, undefined, undefined, undefined, 12, 1)});
}
return output;
