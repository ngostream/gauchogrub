import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, test } from 'vitest'
import DisplayHalls from './DisplayHalls.jsx'

test('all halls show closed until a hall has meals again', () => {
  const menu = Object.fromEntries(
    ['Carrillo', 'De-La-Guerra', 'Portola', 'Ortega'].map(hall =>
      [hall, { Breakfast: {}, Brunch: {}, Lunch: {}, Dinner: {} }]
    )
  )
  const page = data => <MemoryRouter><DisplayHalls menu={data} /></MemoryRouter>
  const { rerender } = render(page(menu))
  expect(screen.getAllByText('Closed today')).toHaveLength(4)

  rerender(page({ ...menu, 'De-La-Guerra': { Lunch: { Grill: ['Pizza'] } } }))
  expect(screen.getAllByText('Closed today')).toHaveLength(3)
  expect(screen.getByRole('link', { name: /De La Guerra Dining Commons/ }).textContent).not.toContain('Closed today')
})
