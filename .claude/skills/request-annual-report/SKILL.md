---
name: request-annual-report
description: Draft a Gmail email asking a company or its share registrar for a printed annual report. Use when the user asks to request an annual report, circular or sustainability report, or shares a photo of a shareholder Request Form.
---

# Request a printed annual report

## Steps

1. Read the request form or AGM notice. Take from it: company name, registrar email, contact persons, documents offered, fields required, and any deadline or other submission method (online portal, signed form).
2. Search Gmail sent mail for earlier requests (`subject:(request printed annual report)`). Follow the format of the latest one and reuse the sender's name and mailing address from it.
3. Request only the documents the user named. Default: Annual Report only. Mention other documents on offer.
4. Look up every form field before asking the user. Use only the user's own records, and never take a relative's or co-applicant's details.
   - CDS account for this counter: dividend payment notices (`notification@m2e-enoc.com.my`, last four digits, also in Outlook) or Bursa CDS statements (`estatement.bursamalaysia.com`; unlocked copies in Gmail sent mail).
   - Shares held: the counter's balance on the latest CDS statement.
   - Mailing address: the CDS statement.
   - Mobile: recent booking or telco emails addressed to the user.
   - I.C. number: only if the form requires it. Look in forms or KYC documents the user has emailed.
   Leave `[FILL IN]` only for what these searches do not find.
5. Create a Gmail draft. Do not send it.
6. Tell the user what is left to fill in, and whether the form also offers an online or signed submission.

## Format

Subject: `Request for Printed Annual Report <year> - <Company> (<NAME AS PER CDS>)`

```
Dear Sir/Madam,

I am a <shareholder|unitholder> of <Company>, and refer to <notice or form, with date>.

I would like to request a printed copy of the following document, to be sent to me by ordinary post at my mailing address:

1. <Company> - Annual Report <year>

My shareholder details are as follows:

Name: <name as per CDS>
CDS Account No.: <number> (<broker>)
Mailing Address: <address, or "as per CDS records">
<any other field the form requires>

Thank you.

Yours faithfully,
<user's name>
```

## Notes

- Plain text body, no Markdown.
- Do not save personal details (IC, CDS numbers, address) in this file or in the repository.
- A plain email is enough: do not ask the user to sign or attach the request form.
