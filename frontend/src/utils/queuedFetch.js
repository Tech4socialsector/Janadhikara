// Fetch a useCall resource without cancelling the one already running. useCall aborts a request when it is asked again
// before the last one came back, and frappe-ui then logs an AbortError. A list or a picker is asked again whenever its
// settings move (columns, filters, the doctype's details arriving), so instead: while a fetch runs, note that another
// is wanted, and run one more when it ends - with the settings as they are by then, so the result is still the latest.
export function queuedFetch(resource) {
  let again = false
  let running = null
  return function run() {
    if (running) {
      again = true
      return running
    }
    running = Promise.resolve(resource.fetch()).finally(() => {
      running = null
      if (again) {
        again = false
        run().catch(() => {}) // its failure shows on resource.error, like any fetch
      }
    })
    return running
  }
}
