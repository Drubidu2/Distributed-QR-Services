const result = byId('result')

function add(tag, text = '') {
    const node = document.createElement(tag)
    node.textContent = text
    result.append(node)
    return node
}

function button(label, callback) {
    add('button', label).onclick = () => action(callback)
}

async function openCode(value) {
    result.hidden = false
    result.replaceChildren()
    const code = value.trim().replace(/^\/+/, '')
    if (/^users\/[\w-]+$/.test(code)) return showUser(code.split('/')[1])
    if (!/^(rooms|restaurants)\/[1-9]\d*$/.test(code)) throw new Error('Unknown campus code.')
    const [, id] = code.split('/')
    const data = await api('/api/' + code)
    add('h2', data.room ? data.room.name : data.name)
    if (me) {
        const people = await api('/api/checked_in/' + code)
        add('p', 'Checked in · ' + people.count)
        button('Check in', async () => {
            await api('/api/check_in/' + code + '/' + me, {})
            await openCode(code)
            return 'Checked in at ' + code
        })
    }
    if (data.room) {
        add('p', 'Capacity · ' + data.room.capacity)
        for (const row of data.schedule) {
            add('p', [row.day, row.slot_start, row.slot_end, row.name].join(' · '))
        }
        return
    }
    add('p', data.menu.join(' · '))
    if (me) {
        button('Reserve', async () => {
            const receipt = await api('/api/' + id + '/reserve', {})
            return 'Reservation #' + receipt.reservation_id
        })
        add('h3', 'Review your meal')
        const rating = add('select')
        for (let n = 5; n > 0; n--) rating.add(new Option(n + '/5', n))
        const review = add('input')
        review.placeholder = 'Review'
        button('Submit', async () => {
            await api('/api/' + id + '/review/' + me, {rating:Number(rating.value),review:review.value})
            await openCode(code)
        })
    }
    const reviews = await api('/api/' + id + '/reviews')
    for (const row of reviews.reviews) add('p', [row.user_id,row.rating + '/5',row.review].join(' · '))
}

byId('search').onsubmit = event => {
    event.preventDefault()
    action(() => openCode(byId('code').value))
}
if ('BarcodeDetector' in window) {
    byId('scan').hidden = false
    byId('image').onchange = () => action(async () => {
        const reader = new BarcodeDetector({formats:['qr_code']})
        const [code] = await reader.detect(await createImageBitmap(byId('image').files[0]))
        if (!code) throw new Error('No QR code found.')
        byId('code').value = code.rawValue
        await openCode(code.rawValue)
    })
}
