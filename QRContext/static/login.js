const byId = id => document.getElementById(id)
const me = document.body.dataset.user

async function api(path, body) {
    const options = body === undefined ? {} : {
        method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
    }
    const response = await fetch(path, options)
    const data = await response.json()
    if (!response.ok) throw new Error(data.error || 'Request failed.')
    return data
}

async function action(callback) {
    const status = byId('status')
    status.textContent = ''
    try {
        status.textContent = await callback() || ''
    } catch (error) {
        status.textContent = error.message
    }
}

document.querySelectorAll('[data-account]').forEach(button => {
    button.onclick = () => action(async () => {
        await api('/demo', {username: button.dataset.account})
        location.reload()
    })
})
if (me) {
    byId('logout').onclick = () => action(async () => {
        await api('/logout', {})
        location.reload()
    })
    byId('leave').onclick = () => action(async () => {
        await api('/api/check_out/' + me, {})
        return 'Checked out.'
    })
}
