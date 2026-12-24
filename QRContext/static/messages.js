async function showUser(user) {
    add('h2', user)
    if (!me || me === user) return
    const list = await api('/api/friends/' + me)
    const friend = list.friends.find(row => row.username === user)
    button(friend ? 'Remove friend' : 'Add friend', async () => {
        await api(friend ? '/api/remove_friend' : '/api/add_friend', {friend: user})
        await openCode('users/' + user)
    })
    if (!friend) return
    if (!friend.confirmed) {
        add('p', 'Waiting for the other person to add you.')
        return
    }
    const info = await api('/api/location/' + user)
    add('p', info.place || 'Currently checked out')
    const data = await api('/api/conversation/' + me + '/' + user)
    for (const row of data.messages) add('p', row.sender + ' · ' + row.message)
    const message = add('input')
    message.placeholder = 'Write a message'
    button('Send', async () => {
        await api('/api/sendmessage/' + me, {destination:user, message:message.value})
        await openCode('users/' + user)
    })
}
