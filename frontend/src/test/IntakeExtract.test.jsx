import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import IntakeExtract from '../features/intake/IntakeExtract';
import { intakeAPI } from '../features/intake/api';

vi.mock('../features/intake/api', () => ({
  intakeAPI: { extract: vi.fn(), submitRecord: vi.fn() },
}));

const field = (value, status = 'extracted', reason = '') => ({ value, status, reason });
const fields = {
  OperatorControlNumber: field('DAL123'),
  DifficultyDate: field('2024-03-01'),
  SubmissionDate: field('2024-03-05'),
  RegistryNNumber: field('895FD'),
  AircraftMake: field('BOEING'),
  AircraftModel: field('777'),
  AircraftSerialNumber: field(null, 'missing', 'not stated in the text'),
  PartName: field('Hydraulic Pump', 'ambiguous', 'new part name'),
  PartCondition: field('leaking'),
  PartLocation: field('left wing'),
  JASCCode: field('2910'),
  Discrepancy: field('pump leaking'),
};

const renderPage = () => render(<MemoryRouter><IntakeExtract /></MemoryRouter>);
const extract = async () => {
  fireEvent.change(screen.getByLabelText('Report text'), { target: { value: 'some report' } });
  fireEvent.click(screen.getByRole('button', { name: 'Extract' }));
  await screen.findByText('Check the fields');
};

beforeEach(() => vi.resetAllMocks());

describe('IntakeExtract', () => {
  it('disables Extract until there is text', () => {
    renderPage();
    expect(screen.getByRole('button', { name: 'Extract' })).toBeDisabled();
  });

  it('shows a status chip and reason for each field', async () => {
    intakeAPI.extract.mockResolvedValue({ data: { source: 'text', fields } });
    renderPage();
    await extract();
    expect(screen.getByLabelText('Part name')).toHaveValue('Hydraulic Pump');
    expect(screen.getByText('new part name')).toBeInTheDocument();
    expect(screen.getAllByText('not stated in the text').length).toBeGreaterThan(0);
    expect(screen.getAllByText('extracted')).toHaveLength(10);
    expect(screen.getByText('missing')).toBeInTheDocument();
    expect(screen.getByText('ambiguous')).toBeInTheDocument();
    expect(screen.getAllByText('not stored by this form')).toHaveLength(5);
    expect(screen.getByLabelText('Aircraft make')).toBeDisabled();
    expect(screen.getByText(/calibrated policy is not wired/)).toBeInTheDocument();
  });

  it('sends the extract request as multipart text', async () => {
    intakeAPI.extract.mockResolvedValue({ data: { source: 'text', fields } });
    renderPage();
    await extract();
    expect(intakeAPI.extract.mock.calls[0][0].get('text')).toBe('some report');
  });

  it('confirm sends the edited values for stored fields only, then shows the record id and outcome', async () => {
    intakeAPI.extract.mockResolvedValue({ data: { source: 'text', fields } });
    intakeAPI.submitRecord.mockResolvedValue({
      data: { record_id: 'DEMO1', route: 'needs_review', status_applied: 'needs_review', classification: { rationale: 'because' } },
    });
    renderPage();
    await extract();
    fireEvent.change(screen.getByLabelText('Part name'), { target: { value: 'Hydraulic Pump 2' } });
    fireEvent.click(screen.getByRole('button', { name: 'Confirm and create record' }));
    expect(await screen.findByText('Record created')).toBeInTheDocument();
    expect(intakeAPI.submitRecord).toHaveBeenCalledWith({
      tail_number: '895FD',
      date: '2024-03-01',
      part_name: 'Hydraulic Pump 2',
      condition: 'leaking',
      location: 'left wing',
      jasc_code: '2910',
      discrepancy: 'pump leaking',
    });
    expect(screen.getByText('DEMO1')).toBeInTheDocument();
    expect(screen.getByText('because')).toBeInTheDocument();
  });

  it('does not confirm while a required field is empty', async () => {
    const gap = { ...fields, RegistryNNumber: field(null, 'missing', 'not stated in the text') };
    intakeAPI.extract.mockResolvedValue({ data: { source: 'text', fields: gap } });
    renderPage();
    await extract();
    expect(screen.getByRole('button', { name: 'Confirm and create record' })).toBeDisabled();
    expect(screen.getByText(/Fill in before confirming: Tail number/)).toBeInTheDocument();
  });

  it('shows an extract failure as an error, not as empty', async () => {
    intakeAPI.extract.mockRejectedValue({ response: { status: 415, data: { detail: 'Upload a .txt file, or paste the text' } } });
    renderPage();
    fireEvent.change(screen.getByLabelText('Report text'), { target: { value: 'x' } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Upload a .txt file, or paste the text');
    expect(screen.queryByText('Check the fields')).not.toBeInTheDocument();
  });

  it('shows a create failure inline and keeps the form', async () => {
    intakeAPI.extract.mockResolvedValue({ data: { source: 'text', fields } });
    intakeAPI.submitRecord.mockRejectedValue({ response: { status: 422, data: { detail: 'date must be YYYY-MM-DD or MM/DD/YYYY' } } });
    renderPage();
    await extract();
    fireEvent.click(screen.getByRole('button', { name: 'Confirm and create record' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('date must be'));
    expect(screen.queryByText('Record created')).not.toBeInTheDocument();
    expect(screen.getByLabelText('Part name')).toBeInTheDocument();
  });

  it('sends a chosen file instead of text', async () => {
    intakeAPI.extract.mockResolvedValue({ data: { source: 'txt', fields } });
    renderPage();
    const file = new File(['Tail 895FD pump leaking'], 'r.txt', { type: 'text/plain' });
    fireEvent.change(screen.getByLabelText(/TXT file/), { target: { files: [file] } });
    fireEvent.click(screen.getByRole('button', { name: 'Extract' }));
    await screen.findByText('Check the fields');
    expect(intakeAPI.extract.mock.calls[0][0].get('file')).toBe(file);
  });
});
