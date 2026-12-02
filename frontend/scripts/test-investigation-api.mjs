import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { test } from 'node:test'
import ts from 'typescript'
import axios from 'axios'

// Exercise the actual client with an Axios adapter, without a live LLM call.
const source = readFileSync(new URL('../src/lib/api.ts', import.meta.url), 'utf8')
  .replace('import.meta.env.VITE_API_BASE_URL', 'undefined')
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, esModuleInterop: true },
}).outputText
const module = { exports: {} }
new Function('require', 'module', 'exports', compiled)(createRequire(import.meta.url), module, module.exports)
const { api, createInvestigation, getInvestigation, apiErrorMessage, getDatasets } = module.exports

function response(config, data) {
  return { config, data, status: 200, statusText: 'OK', headers: {} }
}

test('POST sends only the supported fields and allows a long synchronous request', async () => {
  let calls = 0
  api.defaults.adapter = async (config) => {
    calls++
    assert.equal(config.method, 'post')
    assert.equal(config.url, '/investigations')
    assert.deepEqual(JSON.parse(config.data), { dataset: 'test-dataset', question: 'Why did it fail?' })
    assert.equal(config.timeout, 180_000)
    return response(config, { investigation_id: 7 })
  }
  const result = await createInvestigation({ dataset: 'test-dataset', question: 'Why did it fail?', model: 'must-not-send' })
  assert.equal(result.investigation_id, 7)
  assert.equal(calls, 1)
})

test('GET uses persisted investigation route and forwards cancellation', async () => {
  const controller = new AbortController()
  api.defaults.adapter = async (config) => {
    assert.equal(config.method, 'get')
    assert.equal(config.url, '/investigations/7')
    assert.equal(config.signal, controller.signal)
    return response(config, { investigation_id: 7 })
  }
  assert.equal((await getInvestigation('7', controller.signal)).investigation_id, 7)
})

test('dataset response rejects malformed data and preserves real choices', async () => {
  api.defaults.adapter = async (config) => response(config, { datasets: ['one', 'two'] })
  assert.deepEqual(await getDatasets(), ['one', 'two'])
  api.defaults.adapter = async (config) => response(config, { datasets: [42] })
  await assert.rejects(getDatasets(), /Unexpected datasets response/)
})

test('errors distinguish missing reports, unavailable service, validation and uncertain POST outcome', () => {
  const error = (status) => new axios.AxiosError('failed', undefined, undefined, undefined, { status, data: {} })
  assert.match(apiErrorMessage(error(404)), /not found/)
  assert.match(apiErrorMessage(error(503)), /wait/)
  assert.match(apiErrorMessage(error(422)), /five characters/)
  assert.match(apiErrorMessage(new axios.AxiosError('network'), true), /may still be processing/)
})

test('history GET forwards filters, server pagination, sorting, and cancellation', async () => {
  const params = { page: 2, page_size: 10, dataset: 'Apache', status: 'grounded', search: 'timeout', sort_by: 'created_at', order: 'desc' }
  const controller = new AbortController()
  const payload = { records: [], total: 12, page: 2, page_size: 10 }
  api.defaults.adapter = async config => {
    assert.equal(config.method, 'get')
    assert.equal(config.url, '/investigations')
    assert.deepEqual(config.params, params)
    assert.equal(config.signal, controller.signal)
    return response(config, payload)
  }
  assert.deepEqual(await module.exports.getInvestigationHistory(params, controller.signal), payload)
})

test('architecture uses the documented route and forwards cancellation', async () => {
  const controller = new AbortController()
  const payload = { schema_version: '1.0', kind: 'reviewed_documentation', sections: [] }
  api.defaults.adapter = async config => {
    assert.equal(config.url, '/architecture/decisions')
    assert.equal(config.signal, controller.signal)
    return response(config, payload)
  }
  assert.deepEqual(await module.exports.getArchitecture(controller.signal), payload)
  api.defaults.adapter = async config => response(config, { ...payload, schema_version: '2.0' })
  await assert.rejects(module.exports.getArchitecture(), /Unsupported architecture response/)
})

test('configuration and evidence use same-origin routes and forward cancellation', async () => {
  assert.equal(api.defaults.baseURL, '/api/v1')
  const controller = new AbortController()
  api.defaults.adapter = async config => {
    assert.equal(config.url, '/configuration')
    assert.equal(config.signal, controller.signal)
    return response(config, { model: 'configured-model', top_k: 5 })
  }
  assert.equal((await module.exports.getConfiguration(controller.signal)).model, 'configured-model')
  api.defaults.adapter = async config => {
    assert.equal(config.url, '/investigations/7/evidence')
    assert.equal(config.signal, controller.signal)
    return response(config, { status: 'not_recorded', relevant_logs: [], context_logs: [] })
  }
  assert.equal((await module.exports.getEvidence(7, controller.signal)).status, 'not_recorded')
})
