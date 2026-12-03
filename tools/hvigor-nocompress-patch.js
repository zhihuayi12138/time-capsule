// Local-only helper: neutralise hvigor's image-compression extension path so that
// restool does not LoadLibrary libimage_transcoder_shared.dll (blocked by Smart App Control).
const Module = require('module');
const origLoad = Module._load;
Module._load = function (request, parent, isMain) {
  const exp = origLoad.apply(this, arguments);
  if (request && request.indexOf('opt-compression-builder') !== -1 && exp && exp.OptCompressionBuilder) {
    const P = exp.OptCompressionBuilder.prototype;
    if (!P.__dshPatched) {
      P.setExtensionPath = function () { this.optCompressionObj.context.extensionPath = ''; return this; };
      P.__dshPatched = true;
      console.error('[dsh-patch] opt-compression extension path neutralised');
    }
  }
  return exp;
};
