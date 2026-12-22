import { RequestFormContainer } from './features/request-form/RequestForm.container'
import { RequestSearchContainer } from './features/request-search/RequestSearch.container'

export function App() {
  return (
    <main>
      <h1>Support</h1>
      <RequestFormContainer />
      <RequestSearchContainer />
    </main>
  )
}
