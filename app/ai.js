'use strict';
// v2 imports and desk.ai('save', key) continue to target DeepSeek.
const {createProviders} = require('./lib/providers');
module.exports = {createAI:createProviders,createProviders};
