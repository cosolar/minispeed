<template>
  <section class="account-page">
    <div class="account-backdrop" aria-hidden="true"></div>
    <div class="account-glow" aria-hidden="true"></div>
    <div class="container">
      <header class="profile-card">
        <div class="profile-main">
          <div
            class="profile-avatar"
            :class="{ 'has-image': avatarUrl }"
            :style="avatarUrl ? null : avatarStyle"
          >
            <img v-if="avatarUrl" :src="avatarUrl" alt="头像" />
            <template v-else>{{ user.initial }}</template>
          </div>
          <div class="profile-text">
            <h1>
              {{ user.displayName }}
              <span v-if="user.isAdmin" class="role-badge">
                <el-icon :size="11"><Medal /></el-icon>管理员
              </span>
            </h1>
            <p class="profile-meta">
              <span
                ><el-icon><Clock /></el-icon>上次登录：{{ lastLoginText }}</span
              >
              <i class="meta-dot"></i>
              <span
                ><el-icon><Location /></el-icon>登录地：{{ loginPlace }}</span
              >
            </p>
            <p class="profile-sub">
              {{ user.user?.email }} · {{ formatDate(user.user?.created_at, false) }} 加入
            </p>
          </div>
          <div class="profile-actions">
            <button class="solid-btn pill" type="button" @click="router.push('/')">
              <el-icon :size="15"><UploadFilled /></el-icon>
              上传新文件
            </button>
          </div>
        </div>

        <div class="profile-stats">
          <div v-for="item in statCards" :key="item.label" class="stat-item">
            <span class="stat-ic" :class="item.tone">
              <el-icon :size="17"><component :is="item.icon" /></el-icon>
            </span>
            <div class="stat-text">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>
        </div>

        <div v-if="stats.quota_mb" class="quota-row">
          <div class="quota-head">
            <span>存储配额</span>
            <em
              >{{ formatBytes(stats.used_bytes) }} /
              {{ formatBytes(stats.quota_mb * 1024 * 1024) }}</em
            >
          </div>
          <div class="quota-track"><i :style="{ width: quotaPercent + '%' }"></i></div>
        </div>
      </header>

      <div class="account-body">
        <nav class="acc-nav">
          <button
            v-for="item in sections"
            :key="item.key"
            type="button"
            class="acc-nav-item"
            :class="{ active: tab === item.key }"
            @click="switchTab(item.key)"
          >
            <el-icon><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
            <i v-if="item.key === 'recycle' && recycleCount" class="nav-badge">{{
              recycleCount
            }}</i>
          </button>
        </nav>

        <div class="acc-content">
          <!-- 分享管理 / 回收站 -->
          <template v-if="listMode">
            <div class="section-head">
              <div>
                <h3>{{ currentSection.label }}</h3>
                <p>{{ listDesc }}</p>
              </div>
              <div class="head-tools">
                <el-input
                  v-model="keyword"
                  placeholder="搜索文件名 / 备注"
                  clearable
                  :prefix-icon="Search"
                  class="search-input"
                  @keyup.enter="search"
                  @clear="search"
                />
                <el-button :icon="Refresh" :loading="loading" @click="reload">刷新</el-button>
              </div>
            </div>

            <div class="filter-bar">
              <div class="chips">
                <button
                  v-for="item in kindFilters"
                  :key="item.value"
                  type="button"
                  :class="{ active: kind === item.value }"
                  @click="changeKind(item.value)"
                >
                  {{ item.label }}
                </button>
              </div>
              <div v-if="tab === 'shares'" class="chips">
                <button
                  v-for="item in stateFilters"
                  :key="item.value"
                  type="button"
                  :class="{ active: state === item.value }"
                  @click="changeState(item.value)"
                >
                  {{ item.label }}
                </button>
              </div>
            </div>

            <div v-if="selected.size" class="batch-bar">
              <span>已选 {{ selected.size }} 项</span>
              <div class="batch-actions">
                <template v-if="tab === 'recycle'">
                  <button type="button" @click="batchAction('restore')">批量恢复</button>
                  <button type="button" class="danger" @click="batchAction('purge')">
                    彻底删除
                  </button>
                </template>
                <template v-else>
                  <button type="button" class="danger" @click="batchAction('delete')">
                    移入回收站
                  </button>
                </template>
                <button type="button" class="plain" @click="selected = new Set()">取消选择</button>
              </div>
            </div>

            <!-- 桌面表格 -->
            <div v-if="loading || items.length" class="table-shell desktop-only">
              <el-table
                v-loading="loading"
                :data="items"
                class="history-table"
                @selection-change="onSelectionChange"
              >
                <el-table-column type="selection" width="42" />
                <el-table-column label="名称" min-width="260">
                  <template #default="{ row }">
                    <div class="file-cell">
                      <FileTypeIcon
                        :kind="row.kind === 'text' ? 'doc' : fileKind(row.filename)"
                        :size="34"
                      />
                      <div>
                        <strong :title="rowTitle(row)">{{ rowTitle(row) }}</strong>
                        <span>
                          {{ formatBytes(row.size) }} · {{ formatDate(row.created_at) }}
                          <template v-if="row.note"> · {{ row.note }}</template>
                        </span>
                      </div>
                    </div>
                  </template>
                </el-table-column>
                <el-table-column label="提取码" width="118">
                  <template #default="{ row }">
                    <button
                      class="code-chip"
                      type="button"
                      title="点击复制提取码"
                      @click="copy(row.code)"
                    >
                      {{ row.code }}
                    </button>
                  </template>
                </el-table-column>
                <el-table-column label="访问" width="100">
                  <template #default="{ row }">
                    <span class="access-tag" :class="row.access_level">{{
                      accessText(row.access_level)
                    }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="状态" width="96">
                  <template #default="{ row }">
                    <span class="state" :class="`is-${row.status}`">{{
                      statusText(row.status)
                    }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="取件" width="96" align="center">
                  <template #default="{ row }"
                    >{{ row.download_count }}/{{ row.max_downloads || '不限' }}</template
                  >
                </el-table-column>
                <el-table-column label="有效期" min-width="130">
                  <template #default="{ row }">
                    <span class="muted">{{
                      row.expire_at ? remaining(row.expire_at) : '永久有效'
                    }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="150" fixed="right">
                  <template #default="{ row }">
                    <div v-if="tab === 'recycle'" class="row-actions">
                      <button type="button" @click="restore(row)">恢复</button>
                      <button class="danger" type="button" @click="purge(row)">彻底删除</button>
                    </div>
                    <div v-else class="row-actions">
                      <button class="primary" type="button" @click="copy(linkOf(row))">
                        复制链接
                      </button>
                      <el-dropdown
                        trigger="click"
                        placement="bottom-end"
                        @command="(cmd) => onRowCommand(cmd, row)"
                      >
                        <button class="more" type="button">
                          更多
                          <el-icon :size="11"><ArrowDown /></el-icon>
                        </button>
                        <template #dropdown>
                          <el-dropdown-menu>
                            <el-dropdown-item command="edit"
                              ><el-icon><EditPen /></el-icon> 编辑设置</el-dropdown-item
                            >
                            <el-dropdown-item command="detail"
                              ><el-icon><Clock /></el-icon> 取件明细</el-dropdown-item
                            >
                            <el-dropdown-item command="code"
                              ><el-icon><RefreshRight /></el-icon> 重置提取码</el-dropdown-item
                            >
                            <el-dropdown-item command="destroy" divided
                              ><el-icon><Warning /></el-icon> 提前销毁</el-dropdown-item
                            >
                            <el-dropdown-item command="delete"
                              ><el-icon><Delete /></el-icon> 移入回收站</el-dropdown-item
                            >
                          </el-dropdown-menu>
                        </template>
                      </el-dropdown>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <!-- 移动端卡片 -->
            <div v-if="loading || items.length" v-loading="loading" class="mobile-only card-list">
              <article v-for="row in items" :key="row.id" class="share-card">
                <div class="card-top">
                  <FileTypeIcon
                    :kind="row.kind === 'text' ? 'doc' : fileKind(row.filename)"
                    :size="38"
                  />
                  <div class="card-title">
                    <strong>{{ rowTitle(row) }}</strong>
                    <span>{{ formatBytes(row.size) }} · {{ formatDate(row.created_at) }}</span>
                  </div>
                  <span class="state" :class="`is-${row.status}`">{{
                    statusText(row.status)
                  }}</span>
                </div>
                <div class="card-meta">
                  <button class="code-chip" type="button" @click="copy(row.code)">
                    {{ row.code }}
                  </button>
                  <span class="access-tag" :class="row.access_level">{{
                    accessText(row.access_level)
                  }}</span>
                  <span class="muted">{{
                    row.expire_at ? remaining(row.expire_at) : '永久有效'
                  }}</span>
                  <span class="muted"
                    >取件 {{ row.download_count }}/{{ row.max_downloads || '不限' }}</span
                  >
                </div>
                <div class="card-actions">
                  <template v-if="tab === 'recycle'">
                    <button class="primary" type="button" @click="restore(row)">恢复</button>
                    <button class="danger" type="button" @click="purge(row)">彻底删除</button>
                  </template>
                  <template v-else>
                    <button class="primary" type="button" @click="copy(linkOf(row))">
                      复制链接
                    </button>
                    <el-dropdown
                      trigger="click"
                      placement="bottom-end"
                      @command="(cmd) => onRowCommand(cmd, row)"
                    >
                      <button class="more" type="button">
                        更多操作 <el-icon :size="11"><ArrowDown /></el-icon>
                      </button>
                      <template #dropdown>
                        <el-dropdown-menu>
                          <el-dropdown-item command="edit">编辑设置</el-dropdown-item>
                          <el-dropdown-item command="detail">取件明细</el-dropdown-item>
                          <el-dropdown-item command="code">重置提取码</el-dropdown-item>
                          <el-dropdown-item command="destroy" divided>提前销毁</el-dropdown-item>
                          <el-dropdown-item command="delete">移入回收站</el-dropdown-item>
                        </el-dropdown-menu>
                      </template>
                    </el-dropdown>
                  </template>
                </div>
              </article>
            </div>

            <div v-if="!loading && !items.length" class="empty-state">
              <div class="empty-icon">
                <el-icon><Box /></el-icon>
              </div>
              <strong>{{ emptyText }}</strong>
              <p>{{ emptyDesc }}</p>
              <button class="solid-btn" type="button" @click="router.push('/')">去传文件</button>
            </div>

            <div v-if="total > 0" class="pager">
              <el-pagination
                v-model:current-page="page"
                v-model:page-size="pageSize"
                :total="total"
                :page-sizes="[10, 20, 50]"
                layout="total, sizes, prev, pager, next"
                background
                @current-change="load"
                @size-change="search"
              />
            </div>
          </template>

          <!-- 取件记录 -->
          <template v-else-if="tab === 'pickups'">
            <div class="section-head">
              <div>
                <h3>取件记录</h3>
                <p>你成功取过的文件与文本，可再次打开；记录只对自己可见。</p>
              </div>
              <div class="head-tools">
                <el-input
                  v-model="pickupKeyword"
                  placeholder="搜索取件文件名"
                  clearable
                  :prefix-icon="Search"
                  class="search-input"
                  @keyup.enter="searchPickups"
                  @clear="searchPickups"
                />
                <el-button :icon="Refresh" :loading="pickupLoading" @click="loadPickups"
                  >刷新</el-button
                >
              </div>
            </div>

            <div v-if="pickupLoading || pickups.length" class="pickup-list">
              <div v-for="row in pickups" :key="row.id" class="pickup-item">
                <div class="pickup-icon">
                  <el-icon><Download /></el-icon>
                </div>
                <div class="pickup-main">
                  <strong>{{ row.kind === 'text' ? '文本分享' : row.filename || '文件' }}</strong>
                  <span
                    >{{ formatBytes(row.size) }} · {{ formatDate(row.created_at) }} ·
                    {{ pickupStateText(row) }}</span
                  >
                </div>
                <div class="pickup-actions">
                  <button type="button" :disabled="!row.available" @click="openPickup(row)">
                    再次取件
                  </button>
                  <button class="danger" type="button" @click="removePickup(row)">删除记录</button>
                </div>
              </div>
            </div>

            <div v-if="!pickupLoading && !pickups.length" class="empty-state">
              <div class="empty-icon">
                <el-icon><Download /></el-icon>
              </div>
              <strong>{{ pickupKeyword ? '没有匹配的取件记录' : '还没有取件记录' }}</strong>
              <p>
                {{
                  pickupKeyword
                    ? '换个关键词试试，或清空搜索条件。'
                    : '在首页输入提取码取件后，这里会留下记录。'
                }}
              </p>
              <button class="solid-btn" type="button" @click="router.push('/')">去取件</button>
            </div>

            <div v-if="pickupTotal > 0" class="pager">
              <el-pagination
                v-model:current-page="pickupPage"
                v-model:page-size="pageSize"
                :total="pickupTotal"
                :page-sizes="[10, 20, 50]"
                layout="total, sizes, prev, pager, next"
                background
                @current-change="loadPickups"
                @size-change="searchPickups"
              />
            </div>
          </template>

          <!-- 账号设置 -->
          <template v-else>
            <div class="section-head">
              <div>
                <h3>账号设置</h3>
                <p>管理个人资料、账号安全与登录记录。</p>
              </div>
            </div>

            <div class="settings-grid">
              <section class="settings-card">
                <header class="card-head">
                  <h4>个人资料</h4>
                  <p>昵称与头像配色会显示在顶部身份卡。</p>
                </header>

                <div class="avatar-picker">
                  <button
                    class="avatar-preview"
                    :class="{ 'has-image': avatarUrl }"
                    type="button"
                    :disabled="uploadingAvatar"
                    :style="avatarUrl ? null : avatarStyle"
                    :title="avatarUrl ? '更换头像' : '上传头像'"
                    @click="pickAvatar"
                  >
                    <img v-if="avatarUrl" :src="avatarUrl" alt="当前头像" />
                    <template v-else>{{ user.initial }}</template>
                    <span v-if="uploadingAvatar" class="avatar-mask">上传中</span>
                    <span v-else class="avatar-mask">
                      <el-icon :size="14"><Camera /></el-icon>
                    </span>
                  </button>

                  <div class="avatar-swatches">
                    <div class="avatar-actions">
                      <button
                        class="avatar-upload-btn"
                        type="button"
                        :disabled="uploadingAvatar"
                        @click="pickAvatar"
                      >
                        <el-icon><UploadFilled /></el-icon>
                        {{ uploadingAvatar ? '上传中…' : '上传头像' }}
                      </button>
                      <button
                        v-if="avatarUrl"
                        class="avatar-reset-btn"
                        type="button"
                        @click="removeAvatar"
                      >
                        恢复默认
                      </button>
                    </div>
                    <p class="avatar-tip">
                      大图会自动压缩为 512px WebP，支持 JPG / PNG / WebP / GIF
                    </p>
                    <div class="swatch-line">
                      <span>默认配色</span>
                      <div class="swatch-row">
                        <button
                          v-for="item in AVATAR_THEMES"
                          :key="item.key"
                          type="button"
                          class="swatch"
                          :class="{ active: currentAvatar === item.key }"
                          :style="{ background: item.gradient }"
                          :title="item.label"
                          :aria-pressed="currentAvatar === item.key"
                          @click="selectAvatar(item.key)"
                        />
                      </div>
                    </div>
                    <p v-if="avatarUrl" class="avatar-tip">
                      已使用自定义头像，默认配色将在「恢复默认」后生效
                    </p>
                  </div>
                </div>
                <input
                  ref="avatarInput"
                  type="file"
                  accept="image/*"
                  hidden
                  @change="onAvatarFile"
                />

                <el-form label-position="top" @submit.prevent="saveNickname">
                  <el-form-item label="昵称">
                    <el-input
                      v-model="nickname"
                      maxlength="32"
                      show-word-limit
                      placeholder="给自己起个名字"
                    />
                  </el-form-item>
                  <el-form-item label="登录邮箱">
                    <div class="email-row">
                      <span>{{ user.user?.email }}</span>
                      <el-button link type="primary" @click="openEmailDialog">更换邮箱</el-button>
                    </div>
                  </el-form-item>
                  <button
                    class="solid-btn block"
                    type="button"
                    :disabled="savingProfile"
                    @click="saveNickname"
                  >
                    {{ savingProfile ? '保存中…' : '保存资料' }}
                  </button>
                </el-form>
              </section>

              <section class="settings-card">
                <header class="card-head">
                  <h4>账号安全</h4>
                  <p>建议使用 12 位以上、包含大小写与符号的密码。</p>
                </header>
                <el-form label-position="top" @submit.prevent="changePassword">
                  <el-form-item label="当前密码">
                    <el-input
                      v-model="passwordForm.old_password"
                      type="password"
                      show-password
                      autocomplete="current-password"
                    />
                  </el-form-item>
                  <el-form-item label="新密码">
                    <el-input
                      v-model="passwordForm.new_password"
                      type="password"
                      show-password
                      autocomplete="new-password"
                      placeholder="至少 8 位"
                    />
                  </el-form-item>
                  <div class="strength">
                    <div class="strength-track">
                      <i
                        :class="`tone-${passwordStrength.score}`"
                        :style="{ width: passwordStrength.score * 25 + '%' }"
                      ></i>
                    </div>
                    <span>{{ passwordStrength.label }}</span>
                  </div>
                  <el-form-item label="确认新密码">
                    <el-input
                      v-model="passwordForm.confirm"
                      type="password"
                      show-password
                      autocomplete="new-password"
                    />
                  </el-form-item>
                  <button
                    class="solid-btn block"
                    type="button"
                    :disabled="savingPassword"
                    @click="changePassword"
                  >
                    {{ savingPassword ? '更新中…' : '更新密码' }}
                  </button>
                </el-form>
              </section>

              <section class="settings-card wide">
                <header class="card-head">
                  <h4>登录记录</h4>
                  <p>最近 6 次登录记录，如发现陌生设备请立即修改密码。</p>
                </header>
                <ul v-if="logins.length" class="login-list">
                  <li v-for="(item, index) in logins" :key="item.id">
                    <span class="login-icon"
                      ><el-icon><Monitor /></el-icon
                    ></span>
                    <div class="login-main">
                      <strong>{{ deviceName(item.user_agent) }}</strong>
                      <span>{{ loginPlaceText(item) }} · {{ formatDate(item.created_at) }}</span>
                    </div>
                    <em v-if="index === 0">最近</em>
                  </li>
                </ul>
                <p v-else class="login-empty">暂无登录记录</p>
                <div class="session-row">
                  <span>当前设备：{{ deviceName(currentUA) }}</span>
                  <el-button link type="danger" @click="logout">退出登录</el-button>
                </div>
              </section>
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- 编辑分享 -->
    <el-dialog v-model="editVisible" title="编辑分享" width="520px" align-center>
      <div v-if="editing" class="edit-target">
        <FileTypeIcon
          :kind="editing.kind === 'text' ? 'doc' : fileKind(editing.filename)"
          :size="36"
        />
        <div>
          <strong>{{ rowTitle(editing) }}</strong>
          <span>{{ formatBytes(editing.size) }}</span>
        </div>
      </div>
      <el-form label-position="top" class="edit-form">
        <section class="form-section">
          <div class="form-section__head"><span>基础设置</span><em>有效期与取件次数</em></div>
          <div class="form-grid-2">
            <el-form-item label="有效期">
              <el-select v-model="editForm.expire_hours" style="width: 100%">
                <el-option label="永久有效" :value="0" />
                <el-option label="1 小时" :value="1" />
                <el-option label="6 小时" :value="6" />
                <el-option label="24 小时" :value="24" />
                <el-option label="3 天" :value="72" />
                <el-option label="7 天" :value="168" />
                <el-option label="30 天" :value="720" />
              </el-select>
            </el-form-item>
            <el-form-item label="最大取件次数">
              <el-input-number
                v-model="editForm.max_downloads"
                :min="0"
                :max="1000"
                style="width: 100%"
                controls-position="right"
              />
            </el-form-item>
          </div>
          <el-form-item label="备注">
            <el-input
              v-model="editForm.note"
              maxlength="60"
              placeholder="仅自己可见，如：给设计组的素材"
            />
          </el-form-item>
        </section>

        <section class="form-section">
          <div class="form-section__head"><span>访问方式</span><em>决定对方如何取件</em></div>
          <div class="access-cards access-cards--row">
            <label
              v-for="item in accessOptions"
              :key="item.value"
              class="access-card"
              :class="{ 'is-active': editForm.access_level === item.value }"
            >
              <input v-model="editForm.access_level" type="radio" :value="item.value" />
              <span class="access-card__icon"
                ><el-icon><component :is="item.icon" /></el-icon
              ></span>
              <span class="access-card__body">
                <strong>{{ item.title }}</strong>
                <small>{{ item.desc }}</small>
              </span>
              <span class="access-card__check"
                ><el-icon><Check /></el-icon
              ></span>
            </label>
          </div>
          <p class="access-hint">{{ editAccessHint }}</p>
          <div v-if="editForm.access_level === 'password'" class="access-extra">
            <el-input
              v-model="editForm.access_password"
              type="password"
              show-password
              maxlength="64"
              :placeholder="
                editing?.has_password ? '留空表示不修改现有密码' : '设置访问密码，取件时需额外输入'
              "
            />
          </div>
        </section>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingEdit" @click="saveEdit">保存修改</el-button>
      </template>
    </el-dialog>

    <!-- 取件明细 -->
    <el-dialog v-model="detailVisible" title="取件明细" width="480px" align-center>
      <div v-if="detailLoading" class="detail-loading">加载中…</div>
      <div v-else-if="detailRows.length" class="detail-list">
        <div v-for="row in detailRows" :key="row.id" class="detail-item">
          <span class="dot-line"></span>
          <div>
            <strong>{{ formatDate(row.created_at) }}</strong>
            <span>{{ row.ip || '未知来源' }}</span>
          </div>
        </div>
      </div>
      <div v-else class="detail-empty">暂时还没有取件记录</div>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 更换邮箱 -->
    <el-dialog v-model="emailVisible" title="更换登录邮箱" width="420px" align-center>
      <el-form label-position="top">
        <el-form-item label="新邮箱">
          <el-input v-model="emailForm.email" placeholder="name@example.com" />
        </el-form-item>
        <el-form-item label="验证码">
          <div class="code-row">
            <el-input v-model="emailForm.code" maxlength="6" placeholder="6 位验证码" />
            <el-button
              :disabled="codeCountdown > 0 || sendingCode"
              :loading="sendingCode"
              @click="sendEmailCode"
            >
              {{ codeCountdown > 0 ? `${codeCountdown} 秒` : '发送验证码' }}
            </el-button>
          </div>
        </el-form-item>
      </el-form>
      <p class="dialog-tip">验证码会发送到新邮箱，验证通过后旧邮箱立即失效，并需要用新邮箱登录。</p>
      <template #footer>
        <el-button @click="emailVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingEmail" @click="submitEmail">确认更换</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowDown,
  Box,
  Camera,
  Clock,
  Coin,
  Delete,
  Download,
  EditPen,
  Files,
  Key,
  Link,
  Location,
  Lock,
  Medal,
  Monitor,
  Promotion,
  Refresh,
  RefreshRight,
  Search,
  Setting,
  UploadFilled,
  Warning
} from '@element-plus/icons-vue'
import FileTypeIcon from '@/components/FileTypeIcon.vue'
import {
  userBatchShares,
  userChangeEmail,
  userChangePassword,
  userDeletePickup,
  userDeleteAvatar,
  userDeleteShare,
  userDestroyShare,
  userLogins,
  userPickups,
  userProfile,
  userPurgeShare,
  userResetShareCode,
  userRestoreShare,
  userSendEmailCode,
  userSharePickups,
  userShares,
  userStats,
  userUpdateProfile,
  userUploadAvatar,
  userUpdateShare
} from '@/api'
import { useUserStore } from '@/stores/user'
import { fileKind, formatBytes, formatDate, remaining } from '@/utils/format'

const router = useRouter()
const route = useRoute()
const user = useUserStore()

const AVATAR_THEMES = [
  { key: 'teal', label: '清野绿', gradient: 'linear-gradient(145deg, #7fe3d9, #1a8683)' },
  { key: 'ocean', label: '深海蓝', gradient: 'linear-gradient(145deg, #a8c6ff, #1f57bd)' },
  { key: 'sunset', label: '暖霞橙', gradient: 'linear-gradient(145deg, #ffc09a, #c4531f)' },
  { key: 'violet', label: '夜幕紫', gradient: 'linear-gradient(145deg, #cdbcff, #6643d1)' },
  { key: 'sakura', label: '樱粉', gradient: 'linear-gradient(145deg, #ffc7d9, #cd4575)' }
]

const sections = [
  {
    key: 'shares',
    label: '分享管理',
    desc: '文件与文本分享都在这里，可随时调整有效期、密码与提取码。',
    icon: Files
  },
  { key: 'pickups', label: '取件记录', desc: '你取过的文件与文本记录。', icon: Download },
  {
    key: 'recycle',
    label: '回收站',
    desc: '删除的分享会保留一段时间，可恢复或彻底清除。',
    icon: Delete
  },
  { key: 'settings', label: '账号设置', desc: '昵称、密码与账号信息。', icon: Setting }
]

const sectionKeys = new Set(sections.map((item) => item.key))

function resolveQuery(value) {
  if (value === 'uploads') return { tab: 'shares', kind: 'file' }
  if (value === 'texts') return { tab: 'shares', kind: 'text' }
  return { tab: sectionKeys.has(String(value || '')) ? String(value) : 'shares', kind: 'all' }
}

const initial = resolveQuery(route.query.tab)
const tab = ref(initial.tab)
const kind = ref(initial.kind)
const state = ref('all')
const keyword = ref('')
const loading = ref(false)
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const selected = ref(new Set())
const recycleCount = ref(0)
const stats = reactive({
  total: 0,
  active: 0,
  expiring_soon: 0,
  pickups_7d: 0,
  used_bytes: 0,
  quota_mb: 0
})

const pickups = ref([])
const pickupTotal = ref(0)
const pickupPage = ref(1)
const pickupLoading = ref(false)
const pickupKeyword = ref('')

const nickname = ref('')
const savingProfile = ref(false)
const savingPassword = ref(false)
const passwordForm = reactive({ old_password: '', new_password: '', confirm: '' })
const avatarInput = ref(null)
const uploadingAvatar = ref(false)

const logins = ref([])
const currentUA = navigator.userAgent || ''

const editVisible = ref(false)
const savingEdit = ref(false)
const editing = ref(null)
const editForm = reactive({
  expire_hours: 24,
  max_downloads: 0,
  access_level: 'code',
  access_password: '',
  note: ''
})

const accessOptions = [
  { value: 'code', title: '提取码', desc: '对方可只凭 6 位码取件，也可直接打开链接', icon: Key },
  { value: 'link', title: '仅链接', desc: '只能通过完整链接取件，单独输入提取码无效', icon: Link },
  { value: 'password', title: '提取码 + 密码', desc: '对方需同时输入 6 位码与访问密码', icon: Lock }
]

const editAccessHint = computed(
  () => accessOptions.find((item) => item.value === editForm.access_level)?.desc || ''
)

const detailVisible = ref(false)
const detailLoading = ref(false)
const detailRows = ref([])

const emailVisible = ref(false)
const savingEmail = ref(false)
const sendingCode = ref(false)
const codeCountdown = ref(0)
const emailForm = reactive({ email: '', code: '' })
let countdownTimer = null

const kindFilters = [
  { label: '全部', value: 'all' },
  { label: '文件', value: 'file' },
  { label: '文本', value: 'text' }
]

const stateFilters = [
  { label: '全部', value: 'all' },
  { label: '进行中', value: 'active' },
  { label: '已失效', value: 'invalid' }
]

const currentSection = computed(
  () => sections.find((item) => item.key === tab.value) || sections[0]
)
const listMode = computed(() => ['shares', 'recycle'].includes(tab.value))

const listDesc = computed(() => {
  if (tab.value === 'recycle') return '回收站中的分享提取码已失效，恢复后链接与提取码继续可用。'
  return '文件与文本分享都在这里，可筛选类型与状态后批量管理。'
})

const avatarStyle = computed(() => {
  const theme = AVATAR_THEMES.find((item) => item.key === currentAvatar.value) || AVATAR_THEMES[0]
  return { background: theme.gradient }
})

const currentAvatar = computed(() => user.user?.avatar_color || 'teal')
const avatarUrl = computed(() => user.user?.avatar_url || '')

const quotaPercent = computed(() => {
  if (!stats.quota_mb) return 0
  return Math.min(100, Math.round((stats.used_bytes / (stats.quota_mb * 1024 * 1024)) * 100))
})

const statCards = computed(() => [
  { label: '进行中', value: stats.active, icon: Promotion, tone: 'mint' },
  { label: '7 天内到期', value: stats.expiring_soon, icon: Clock, tone: 'blue' },
  { label: '存储占用', value: formatBytes(stats.used_bytes), icon: Coin, tone: 'teal' },
  { label: '近 7 天被取件', value: stats.pickups_7d, icon: Download, tone: 'violet' }
])

const lastLoginText = computed(() =>
  user.user?.last_login_at ? formatDate(user.user.last_login_at) : '暂无记录'
)

const loginPlace = computed(() => {
  const ip = user.user?.last_login_ip || ''
  if (!ip) return '本地'
  const location = user.user?.last_login_location || ''
  if (location) return `${location} · ${ip}`
  return ['127.0.0.1', '::1', 'localhost'].includes(ip) ? '本地' : ip
})

const passwordStrength = computed(() => {
  const value = passwordForm.new_password || ''
  if (!value) return { score: 0, label: '未填写' }
  let score = 1
  if (value.length >= 10) score += 1
  if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score += 1
  if (/\d/.test(value) && /[^A-Za-z0-9]/.test(value)) score += 1
  const labels = ['太简单', '偏弱', '一般', '较强', '很强']
  return { score, label: labels[Math.min(score, 4)] }
})

const emptyText = computed(() => {
  if (keyword.value) return '没有匹配的分享'
  return tab.value === 'recycle' ? '回收站是空的' : '这里还是空的'
})

const emptyDesc = computed(() => {
  if (keyword.value) return '换个关键词试试，或清空搜索条件。'
  return tab.value === 'recycle'
    ? '删除的分享会先进入回收站，到期前都可以恢复。'
    : '登录状态下上传文件或文本，记录就会出现在这里。'
})

const statusLabel = {
  active: '进行中',
  expired: '已过期',
  exhausted: '次数用尽',
  deleted: '回收站',
  destroyed: '已销毁'
}

function statusText(status) {
  return statusLabel[status] || status
}

function pickupStateText(row) {
  if (row.available) return '仍可取件'
  return (
    { expired: '已过期', exhausted: '次数用尽', deleted: '已删除', destroyed: '已销毁' }[
      row.status
    ] || '已失效'
  )
}

function accessText(level) {
  return { link: '仅链接', password: '密码保护' }[level] || '提取码'
}

function rowTitle(row) {
  return row.kind === 'text' ? '文本分享' : row.filename || '未命名文件'
}

function deviceName(ua = '') {
  const text = String(ua).toLowerCase()
  const browser = text.includes('edg/')
    ? 'Edge'
    : text.includes('firefox') || text.includes('fxios')
      ? 'Firefox'
      : text.includes('chrome') || text.includes('crios')
        ? 'Chrome'
        : text.includes('safari')
          ? 'Safari'
          : '浏览器'
  const system = text.includes('windows')
    ? 'Windows'
    : text.includes('mac os')
      ? 'macOS'
      : text.includes('android')
        ? 'Android'
        : text.includes('iphone') || text.includes('ipad')
          ? 'iOS'
          : text.includes('linux')
            ? 'Linux'
            : '未知系统'
  return `${browser} · ${system}`
}

function loginPlaceText(item = {}) {
  const ip = item.ip || '未知 IP'
  return item.location ? `${item.location} · ${ip}` : ip
}

function linkOf(row) {
  const base = `${window.location.origin}/p/${row.code}`
  return row.access_level === 'link' && row.link_key
    ? `${base}?k=${encodeURIComponent(row.link_key)}`
    : base
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制')
  } catch {
    const input = document.createElement('textarea')
    input.value = text
    document.body.appendChild(input)
    input.select()
    document.execCommand('copy')
    document.body.removeChild(input)
    ElMessage.success('已复制')
  }
}

function syncQuery() {
  const query = { ...route.query }
  if (tab.value === 'shares') delete query.tab
  else query.tab = tab.value
  router.replace({ path: '/account', query })
}

function switchTab(key, syncUrl = true) {
  tab.value = key
  page.value = 1
  keyword.value = ''
  state.value = 'all'
  kind.value = 'all'
  selected.value = new Set()
  if (syncUrl) syncQuery()
  if (key === 'pickups') loadPickups()
  else if (listMode.value) load()
  else if (key === 'settings') loadLogins()
}

watch(
  () => route.query.tab,
  (value) => {
    const next = resolveQuery(value)
    if (next.tab === tab.value && next.kind === kind.value) return
    tab.value = next.tab
    kind.value = next.kind
    page.value = 1
    if (next.tab === 'pickups') loadPickups()
    else if (listMode.value) load()
    else loadLogins()
  }
)

function changeKind(value) {
  kind.value = value
  search()
}

function changeState(value) {
  state.value = value
  search()
}

function search() {
  page.value = 1
  load()
}

function reload() {
  if (listMode.value) load()
  else if (tab.value === 'pickups') loadPickups()
  else loadLogins()
}

async function load() {
  loading.value = true
  try {
    const stateParam =
      tab.value === 'recycle' ? 'deleted' : state.value === 'invalid' ? 'invalid' : state.value
    const list = await userShares({
      page: page.value,
      size: pageSize.value,
      keyword: keyword.value || undefined,
      kind: kind.value === 'all' ? undefined : kind.value,
      state: stateParam
    })
    items.value = list.items
    total.value = list.total
    await Promise.all([loadStats(), loadRecycleCount()])
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

async function loadStats() {
  try {
    Object.assign(stats, await userStats())
  } catch {
    /* ignore */
  }
}

async function loadRecycleCount() {
  try {
    const data = await userShares({ page: 1, size: 1, state: 'deleted' })
    recycleCount.value = data.total
  } catch {
    recycleCount.value = 0
  }
}

async function loadLogins() {
  try {
    const data = await userLogins(6)
    logins.value = data.items || []
  } catch {
    logins.value = []
  }
}

async function loadPickups() {
  pickupLoading.value = true
  try {
    const data = await userPickups({
      page: pickupPage.value,
      size: pageSize.value,
      keyword: pickupKeyword.value || undefined
    })
    pickups.value = data.items
    pickupTotal.value = data.total
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    pickupLoading.value = false
  }
}

function searchPickups() {
  pickupPage.value = 1
  loadPickups()
}

function onSelectionChange(rows) {
  selected.value = new Set(rows.map((row) => row.id))
}

function onRowCommand(command, row) {
  if (command === 'edit') openEdit(row)
  else if (command === 'detail') openDetail(row)
  else if (command === 'code') resetCode(row)
  else if (command === 'destroy') destroy(row)
  else if (command === 'delete') remove(row)
}

function openPickup(row) {
  if (!row.available || !row.code) return
  window.open(`/p/${row.code}`, '_blank', 'noopener')
}

async function removePickup(row) {
  try {
    await ElMessageBox.confirm('仅删除这条取件记录，不会影响对方的分享。', '删除取件记录？', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await userDeletePickup(row.id)
    ElMessage.success('已删除')
    if (pickups.value.length === 1 && pickupPage.value > 1) pickupPage.value -= 1
    await loadPickups()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function batchAction(action) {
  const ids = [...selected.value]
  if (!ids.length) return
  const label = { delete: '移入回收站', restore: '恢复', purge: '彻底删除' }[action]
  try {
    await ElMessageBox.confirm(`确认对 ${ids.length} 条记录执行「${label}」？`, '批量操作', {
      confirmButtonText: label,
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await userBatchShares(ids, action)
    ElMessage.success('操作完成')
    selected.value = new Set()
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm('删除后提取码立即失效，可在回收站中恢复。', '移入回收站？', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await userDeleteShare(row.id)
    ElMessage.success('已移入回收站')
    if (items.value.length === 1 && page.value > 1) page.value -= 1
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function restore(row) {
  try {
    await userRestoreShare(row.id)
    ElMessage.success('已恢复')
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function purge(row) {
  try {
    await ElMessageBox.confirm('彻底删除后无法恢复，密文文件也会被清理。', '确认彻底删除？', {
      confirmButtonText: '彻底删除',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await userPurgeShare(row.id)
    ElMessage.success('已彻底删除')
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function resetCode(row) {
  try {
    await ElMessageBox.confirm(
      '重置后原提取码立即失效，需要重新把新提取码发给对方。',
      '重置提取码？',
      {
        confirmButtonText: '重置',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch {
    return
  }
  try {
    const data = await userResetShareCode(row.id)
    await load()
    await copy(`提取码：${data.code}`)
    ElMessage.success('提取码已重置，并复制到剪贴板')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function destroy(row) {
  try {
    await ElMessageBox.confirm('销毁后内容立即删除且无法恢复。', '提前销毁分享？', {
      confirmButtonText: '销毁',
      cancelButtonText: '取消',
      type: 'warning'
    })
  } catch {
    return
  }
  try {
    await userDestroyShare(row.id)
    ElMessage.success('已销毁')
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function openEdit(row) {
  editing.value = row
  editForm.expire_hours = row.expire_at
    ? Math.max(1, Math.round((new Date(row.expire_at).getTime() - Date.now()) / 3600000))
    : 0
  editForm.max_downloads = row.max_downloads || 0
  editForm.access_level = row.access_level || 'code'
  editForm.access_password = ''
  editForm.note = row.note || ''
  editVisible.value = true
}

async function saveEdit() {
  if (!editing.value) return
  if (
    editForm.access_level === 'password' &&
    !editForm.access_password &&
    !editing.value.has_password
  ) {
    ElMessage.warning('请设置访问密码')
    return
  }
  savingEdit.value = true
  try {
    await userUpdateShare(editing.value.id, {
      expire_hours: editForm.expire_hours,
      max_downloads: editForm.max_downloads,
      access_level: editForm.access_level,
      access_password: editForm.access_password || undefined,
      note: editForm.note
    })
    ElMessage.success('已保存')
    editVisible.value = false
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingEdit.value = false
  }
}

async function openDetail(row) {
  detailVisible.value = true
  detailLoading.value = true
  detailRows.value = []
  try {
    const data = await userSharePickups(row.id)
    detailRows.value = data.items
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    detailLoading.value = false
  }
}

async function saveNickname() {
  if (!nickname.value.trim()) return ElMessage.warning('昵称不能为空')
  savingProfile.value = true
  try {
    const data = await userUpdateProfile({ nickname: nickname.value.trim() })
    user.user = { ...user.user, ...data }
    ElMessage.success('资料已更新')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingProfile.value = false
  }
}

async function selectAvatar(color) {
  if (color === currentAvatar.value) return
  const previous = user.user?.avatar_color || null
  /* 先本地切换，网络慢时也能立即看到选中态；失败再回滚 */
  if (user.user) user.user.avatar_color = color
  try {
    const data = await userUpdateProfile({ avatar_color: color })
    user.user = { ...user.user, ...data }
    ElMessage.success('头像配色已更新')
  } catch (error) {
    if (user.user) user.user.avatar_color = previous
    ElMessage.error(error.message)
  }
}

function pickAvatar() {
  if (uploadingAvatar.value) return
  avatarInput.value?.click()
}

/* 先在浏览器压缩成 512px WebP，避免把几 MB 的原图直接上传 */
async function compressToWebp(file) {
  try {
    const bitmap = await createImageBitmap(file)
    const scale = Math.min(1, 512 / Math.max(bitmap.width, bitmap.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(bitmap.width * scale))
    canvas.height = Math.max(1, Math.round(bitmap.height * scale))
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height)
    if (bitmap.close) bitmap.close()
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/webp', 0.9))
    return blob && blob.type === 'image/webp' ? blob : null
  } catch {
    return null
  }
}

async function onAvatarFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!file.type.startsWith('image/')) return ElMessage.warning('请选择图片文件')
  if (file.size > 20 * 1024 * 1024) return ElMessage.warning('图片不能超过 20 MB')

  uploadingAvatar.value = true
  try {
    const compressed = await compressToWebp(file)
    const payload = compressed
      ? new File([compressed], 'avatar.webp', { type: 'image/webp' })
      : file
    const data = await userUploadAvatar(payload)
    user.user = { ...user.user, ...data }
    ElMessage.success('头像已更新')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    uploadingAvatar.value = false
  }
}

async function removeAvatar() {
  try {
    const data = await userDeleteAvatar()
    user.user = { ...user.user, ...data }
    ElMessage.success('已恢复默认头像')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function openEmailDialog() {
  emailForm.email = ''
  emailForm.code = ''
  emailVisible.value = true
}

function startCountdown() {
  codeCountdown.value = 60
  clearInterval(countdownTimer)
  countdownTimer = setInterval(() => {
    codeCountdown.value -= 1
    if (codeCountdown.value <= 0) clearInterval(countdownTimer)
  }, 1000)
}

async function sendEmailCode() {
  const email = emailForm.email.trim()
  if (!email) return ElMessage.warning('请先填写新邮箱')
  sendingCode.value = true
  try {
    await userSendEmailCode({ email })
    ElMessage.success('验证码已发送，请查收邮件')
    startCountdown()
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    sendingCode.value = false
  }
}

async function submitEmail() {
  const email = emailForm.email.trim()
  if (!email || emailForm.code.trim().length !== 6) {
    ElMessage.warning('请填写新邮箱与 6 位验证码')
    return
  }
  savingEmail.value = true
  try {
    const data = await userChangeEmail({ email, code: emailForm.code.trim() })
    user.user = { ...user.user, ...data }
    emailVisible.value = false
    ElMessage.success('邮箱已更换，请使用新邮箱登录')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingEmail.value = false
  }
}

async function changePassword() {
  if (!passwordForm.old_password || !passwordForm.new_password) {
    ElMessage.warning('请填写完整')
    return
  }
  if (passwordForm.new_password.length < 8) {
    ElMessage.warning('新密码至少 8 位')
    return
  }
  if (passwordForm.new_password !== passwordForm.confirm) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  savingPassword.value = true
  try {
    await userChangePassword({
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password
    })
    ElMessage.success('密码已更新')
    Object.assign(passwordForm, { old_password: '', new_password: '', confirm: '' })
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingPassword.value = false
  }
}

function logout() {
  user.logout()
  router.push('/')
}

onMounted(async () => {
  await user.bootstrap()
  if (!user.loggedIn) {
    router.replace({ name: 'login', query: { redirect: '/account' } })
    return
  }
  nickname.value = user.user?.nickname || ''
  try {
    const profile = await userProfile()
    nickname.value = profile.nickname || nickname.value
    user.user = { ...user.user, ...profile }
  } catch {
    /* ignore */
  }
  if (tab.value === 'pickups') await loadPickups()
  else if (listMode.value) await load()
  else await loadLogins()
  await loadStats()
})

onUnmounted(() => clearInterval(countdownTimer))
</script>

<style scoped>
.account-page {
  position: relative;
  isolation: isolate;
  min-height: calc(100vh - 70px);
  padding: 34px 0 64px;
  overflow: hidden;
}

/* 卡片背后的实景层：毛玻璃只有“背后有东西”才看得出质感 */
.account-backdrop {
  position: absolute;
  inset: -8% -6% auto;
  height: 900px;
  z-index: -2;
  background-image:
    linear-gradient(
      180deg,
      rgb(255 255 255 / 0.3),
      rgb(255 255 255 / 0.55) 68%,
      rgb(255 255 255 / 0.9)
    ),
    var(--hero-image);
  background-size: cover;
  background-position: center 12%;
  filter: blur(32px) saturate(135%);
  transform: scale(1.06);
  opacity: 0.6;
  -webkit-mask-image: linear-gradient(to bottom, #000 0%, #000 56%, transparent 96%);
  mask-image: linear-gradient(to bottom, #000 0%, #000 56%, transparent 96%);
  pointer-events: none;
}

.account-glow {
  position: absolute;
  inset: -20% -10% auto;
  height: 620px;
  z-index: -1;
  background:
    radial-gradient(520px 340px at 18% 20%, rgb(var(--brand-rgb) / 0.22), transparent 65%),
    radial-gradient(460px 300px at 86% 8%, rgb(var(--brand-rgb) / 0.14), transparent 68%);
  pointer-events: none;
}

/* ---------------- 身份卡 ---------------- */
.profile-card {
  position: relative;
  overflow: hidden;
  padding: 26px 28px 20px;
  border-radius: 24px;
  border: 1px solid rgb(255 255 255 / 0.62);
  color: var(--ink-800);
  background:
    radial-gradient(120% 150% at 100% 0%, rgb(255 255 255 / 0.72), transparent 58%),
    linear-gradient(
      158deg,
      rgb(255 255 255 / 0.66),
      rgb(255 255 255 / 0.24) 46%,
      rgb(var(--brand-rgb) / 0.1)
    ),
    rgb(var(--glass-tint) / 0.22);
  backdrop-filter: blur(calc(var(--glass-blur) + 12px)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(calc(var(--glass-blur) + 12px)) saturate(var(--glass-saturate));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.92),
    inset 0 -1px 0 rgb(var(--brand-rgb) / 0.12),
    0 30px 60px -40px rgb(var(--brand-deep-rgb) / 0.45),
    0 2px 8px rgb(9 66 62 / 0.05);
}

.profile-card::after {
  content: '';
  position: absolute;
  right: -150px;
  top: -230px;
  width: 400px;
  height: 400px;
  border-radius: 50%;
  border: 1px solid rgb(var(--brand-rgb) / 0.14);
  box-shadow: 0 0 0 66px rgb(var(--brand-rgb) / 0.05);
  pointer-events: none;
}

.profile-main {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 16px;
}

.profile-avatar {
  position: relative;
  width: 62px;
  height: 62px;
  flex: 0 0 auto;
  border-radius: 20px;
  overflow: hidden;
  display: grid;
  place-items: center;
  font-size: 26px;
  font-weight: 800;
  color: #0b3b37;
  box-shadow:
    0 14px 28px -16px rgb(0 0 0 / 0.45),
    inset 0 0 0 1px rgb(255 255 255 / 0.5);
}

.profile-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.profile-text {
  flex: 1;
  min-width: 0;
}

.profile-text h1 {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 23px;
  letter-spacing: -0.3px;
  color: var(--ink-900);
}

.role-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 9px 2px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0;
  color: #fff;
  background: var(--grad-brand);
  box-shadow:
    0 8px 16px -10px rgb(var(--brand-deep-rgb) / 0.8),
    inset 0 1px 0 rgb(255 255 255 / 0.35);
}

.profile-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 7px;
  font-size: 11.5px;
  color: var(--ink-500);
}

.profile-meta span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.profile-meta .el-icon {
  font-size: 12px;
  color: var(--ink-300);
}

.meta-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--ink-300);
}

.profile-text p {
  font-size: 12px;
  color: var(--ink-400);
  word-break: break-all;
}

.profile-sub {
  margin-top: 4px;
  font-size: 11px;
}

.profile-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.solid-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 38px;
  padding: 0 16px;
  border: 1px solid rgb(255 255 255 / 0.34);
  border-radius: 11px;
  background: var(--grad-brand);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.35),
    0 12px 22px -14px rgb(var(--brand-deep-rgb) / 0.8);
  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease,
    background 0.18s ease;
}

.solid-btn:hover {
  transform: translateY(-1px);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.4),
    0 16px 26px -14px rgb(var(--brand-deep-rgb) / 0.9);
}

.solid-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
  transform: none;
}

.solid-btn.pill {
  height: 40px;
  padding: 0 18px;
  border-radius: 999px;
}

.profile-stats {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  padding: 0 4px;
}

.stat-item + .stat-item {
  border-left: 1px solid var(--line);
  padding-left: 18px;
}

.stat-ic {
  width: 36px;
  height: 36px;
  flex: 0 0 auto;
  border-radius: 12px;
  display: grid;
  place-items: center;
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 0.35);
}

.stat-ic.mint {
  color: var(--brand-600);
  background: rgb(var(--brand-rgb) / 0.13);
}

.stat-ic.blue {
  color: #3b82f6;
  background: rgb(59 130 246 / 0.12);
}

.stat-ic.teal {
  color: #14b8a6;
  background: rgb(20 184 166 / 0.13);
}

.stat-ic.violet {
  color: #6366f1;
  background: rgb(99 102 241 / 0.12);
}

.stat-text {
  min-width: 0;
}

.stat-text span {
  display: block;
  font-size: 10.5px;
  color: var(--ink-400);
}

.stat-text strong {
  display: block;
  margin-top: 2px;
  font-size: 20px;
  color: var(--ink-900);
  letter-spacing: -0.4px;
}

.quota-row {
  position: relative;
  z-index: 1;
  margin-top: 16px;
}

.quota-head {
  display: flex;
  justify-content: space-between;
  margin-bottom: 7px;
  font-size: 11px;
  color: var(--ink-500);
}

.quota-head em {
  font-style: normal;
}

.quota-track {
  height: 6px;
  border-radius: 999px;
  background: rgb(var(--brand-rgb) / 0.14);
  overflow: hidden;
}

.quota-track i {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: var(--grad-brand);
  transition: width 0.3s ease;
}

/* ---------------- 主体 ---------------- */
.account-body {
  display: grid;
  grid-template-columns: 196px minmax(0, 1fr);
  gap: 18px;
  margin-top: 18px;
  align-items: start;
}

.acc-nav {
  position: sticky;
  top: 86px;
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 13px 11px;
  border-radius: 22px;
  border: 1px solid rgb(255 255 255 / 0.62);
  background:
    linear-gradient(
      158deg,
      rgb(255 255 255 / 0.58),
      rgb(255 255 255 / 0.16) 46%,
      rgb(var(--brand-rgb) / 0.12)
    ),
    rgb(var(--glass-tint) / 0.34);
  backdrop-filter: blur(calc(var(--glass-blur) + 6px)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(calc(var(--glass-blur) + 6px)) saturate(var(--glass-saturate));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.92),
    inset 0 -1px 0 rgb(var(--brand-rgb) / 0.16),
    inset 1px 0 0 rgb(255 255 255 / 0.45),
    0 26px 48px -28px rgb(var(--brand-deep-rgb) / 0.6),
    0 3px 8px rgb(9 66 62 / 0.07);
  transform: translateZ(0);
}

/* 顶部高光：玻璃的“受光面” */
.acc-nav::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  background:
    radial-gradient(130% 80% at 14% -12%, rgb(255 255 255 / 0.95), transparent 58%),
    radial-gradient(90% 60% at 100% 0%, rgb(var(--brand-rgb) / 0.26), transparent 68%);
  opacity: 0.85;
}

/* 右下品牌色反光：制造体积感 */
.acc-nav::after {
  content: '';
  position: absolute;
  right: -28px;
  bottom: -30px;
  width: 130px;
  height: 130px;
  border-radius: 50%;
  pointer-events: none;
  background: radial-gradient(circle, rgb(var(--brand-rgb) / 0.35), transparent 68%);
  filter: blur(14px);
  opacity: 0.7;
}

.acc-nav-item {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 10px;
  height: 42px;
  padding: 0 10px;
  border: 1px solid transparent;
  border-radius: 13px;
  background: transparent;
  color: var(--ink-600);
  font-size: 13px;
  text-align: left;
  cursor: pointer;
  transition:
    background 0.2s ease,
    border-color 0.2s ease,
    color 0.2s ease,
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.acc-nav-item .el-icon {
  width: 28px;
  height: 28px;
  flex: 0 0 auto;
  display: grid;
  place-items: center;
  border-radius: 9px;
  font-size: 15px;
  color: var(--brand-600);
  background: linear-gradient(150deg, rgb(255 255 255 / 0.92), rgb(var(--brand-rgb) / 0.16));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.95),
    0 6px 12px -10px rgb(var(--brand-deep-rgb) / 0.75);
  transition:
    background 0.2s ease,
    color 0.2s ease,
    box-shadow 0.2s ease;
}

.acc-nav-item:hover {
  color: var(--brand-700);
  background: rgb(255 255 255 / 0.6);
  border-color: rgb(255 255 255 / 0.75);
  transform: translateX(2px);
  box-shadow: 0 12px 20px -16px rgb(var(--brand-deep-rgb) / 0.75);
}

.acc-nav-item.active {
  color: var(--brand-700);
  border-color: rgb(255 255 255 / 0.92);
  background: linear-gradient(120deg, rgb(255 255 255 / 0.92), rgb(var(--brand-rgb) / 0.1));
  font-weight: 600;
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.95),
    0 10px 18px -14px rgb(var(--brand-deep-rgb) / 0.5);
}

/* 选中标识改用左侧细色条，而不是整块深色填充 */
.acc-nav-item.active::after {
  content: '';
  position: absolute;
  left: 4px;
  top: 50%;
  width: 3px;
  height: 18px;
  border-radius: 999px;
  transform: translateY(-50%);
  background: var(--grad-brand);
}

.acc-nav-item.active .el-icon {
  color: var(--brand-700);
  background: linear-gradient(150deg, rgb(255 255 255 / 0.9), rgb(var(--brand-rgb) / 0.24));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.95),
    0 6px 12px -10px rgb(var(--brand-deep-rgb) / 0.8);
}

.nav-badge {
  margin-left: auto;
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 10px;
  font-style: normal;
  color: var(--brand-700);
  background: rgb(var(--brand-rgb) / 0.12);
  border: 1px solid rgb(var(--brand-rgb) / 0.18);
}

html.dark .acc-nav {
  border-color: rgb(255 255 255 / 0.14);
  background:
    linear-gradient(
      158deg,
      rgb(255 255 255 / 0.1),
      rgb(255 255 255 / 0.03) 46%,
      rgb(var(--brand-rgb) / 0.16)
    ),
    rgb(10 24 23 / 0.55);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.16),
    inset 0 -1px 0 rgb(var(--brand-rgb) / 0.2),
    0 26px 48px -26px rgb(0 0 0 / 0.75);
}

html.dark .acc-nav::before {
  background:
    radial-gradient(130% 80% at 14% -12%, rgb(255 255 255 / 0.16), transparent 58%),
    radial-gradient(90% 60% at 100% 0%, rgb(var(--brand-rgb) / 0.22), transparent 68%);
}

html.dark .acc-nav-item .el-icon {
  background: linear-gradient(150deg, rgb(255 255 255 / 0.14), rgb(var(--brand-rgb) / 0.2));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 0.18);
}

html.dark .acc-nav-item:hover {
  background: rgb(255 255 255 / 0.07);
  border-color: rgb(255 255 255 / 0.14);
}

html.dark .acc-nav-item.active {
  color: #eaf5f3;
  border-color: rgb(255 255 255 / 0.2);
  background: linear-gradient(120deg, rgb(255 255 255 / 0.16), rgb(var(--brand-rgb) / 0.14));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.2),
    0 10px 18px -14px rgb(0 0 0 / 0.7);
}

html.dark .acc-nav-item.active .el-icon {
  color: #eaf5f3;
  background: linear-gradient(150deg, rgb(255 255 255 / 0.2), rgb(var(--brand-rgb) / 0.28));
}

html.dark .nav-badge {
  color: #d8eeea;
  background: rgb(255 255 255 / 0.12);
  border-color: rgb(255 255 255 / 0.16);
}

.acc-content {
  position: relative;
  min-width: 0;
  padding: 18px 18px 20px;
  border-radius: 22px;
  border: 1px solid rgb(255 255 255 / 0.58);
  background:
    linear-gradient(
      158deg,
      rgb(255 255 255 / 0.52),
      rgb(255 255 255 / 0.2) 46%,
      rgb(var(--brand-rgb) / 0.12)
    ),
    rgb(var(--glass-tint) / 0.18);
  backdrop-filter: blur(calc(var(--glass-blur) + 12px)) saturate(var(--glass-saturate));
  -webkit-backdrop-filter: blur(calc(var(--glass-blur) + 12px)) saturate(var(--glass-saturate));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.9),
    inset 0 -1px 0 rgb(var(--brand-rgb) / 0.14),
    inset 1px 0 0 rgb(255 255 255 / 0.4),
    0 32px 64px -36px rgb(var(--brand-deep-rgb) / 0.55),
    0 2px 8px rgb(9 66 62 / 0.06);
}

.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 14px;
}

.section-head h3 {
  font-size: 16px;
  color: var(--ink-900);
}

.section-head p {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.7;
  color: var(--ink-400);
}

.head-tools {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.search-input {
  width: 220px;
}

/* ---------------- 筛选 ---------------- */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.chips {
  display: inline-flex;
  gap: 4px;
  padding: 3px;
  border-radius: 10px;
  border: 1px solid var(--line);
  background: var(--bg-soft);
}

.chips button {
  border: 0;
  border-radius: 7px;
  padding: 4px 10px;
  font-size: 11.5px;
  color: var(--ink-500);
  background: transparent;
  cursor: pointer;
  transition:
    background 0.18s ease,
    color 0.18s ease;
}

.chips button:hover {
  color: var(--brand-700);
}

.chips button.active {
  color: var(--brand-700);
  background: var(--card);
  box-shadow: 0 4px 12px -8px rgb(var(--brand-deep-rgb) / 0.6);
  font-weight: 600;
}

.batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  padding: 8px 12px;
  border-radius: 11px;
  background: var(--brand-50);
  border: 1px solid var(--brand-200);
  font-size: 12px;
  color: var(--brand-700);
}

.batch-actions {
  display: flex;
  gap: 8px;
}

.batch-actions button {
  border: 0;
  background: none;
  padding: 2px 4px;
  font-size: 12px;
  color: var(--brand-700);
  cursor: pointer;
}

.batch-actions button.danger {
  color: #d1453f;
}

.batch-actions button.plain {
  color: var(--ink-400);
}

/* ---------------- 表格 ---------------- */
.history-table {
  --el-table-bg-color: transparent;
  --el-table-tr-bg-color: transparent;
  --el-table-header-bg-color: transparent;
  --el-table-border-color: rgb(var(--brand-rgb) / 0.1);
  --el-table-row-hover-bg-color: rgb(var(--brand-rgb) / 0.045);
  width: 100%;
}

.file-cell {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 0;
}

.file-cell > div {
  min-width: 0;
}

.file-cell strong {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink-800);
}

.file-cell span {
  display: block;
  margin-top: 3px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 10.5px;
  color: var(--ink-400);
}

.code-chip {
  border: 1px dashed rgb(var(--brand-rgb) / 0.4);
  background: var(--brand-50);
  color: var(--brand-700);
  border-radius: 7px;
  padding: 3px 8px;
  font-family: 'DIN Alternate', 'SFMono-Regular', Consolas, monospace;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 1.5px;
  cursor: pointer;
}

.access-tag {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 10.5px;
  color: var(--ink-500);
  background: var(--bg-soft);
  border: 1px solid var(--line);
}

.access-tag.link {
  color: #7c3aed;
  background: rgba(139, 92, 246, 0.1);
  border-color: rgba(139, 92, 246, 0.2);
}

.access-tag.password {
  color: #9a5b06;
  background: rgba(245, 158, 11, 0.12);
  border-color: rgba(245, 158, 11, 0.24);
}

.state {
  display: inline-flex;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
  color: var(--brand-700);
  background: var(--brand-50);
  border: 1px solid var(--brand-200);
}

.state.is-expired,
.state.is-deleted {
  color: var(--ink-500);
  background: var(--bg-soft);
  border-color: var(--line);
}

.state.is-exhausted {
  color: #9a5b06;
  background: rgba(245, 158, 11, 0.12);
  border-color: rgba(245, 158, 11, 0.24);
}

.state.is-destroyed {
  color: #b4342e;
  background: rgba(209, 69, 63, 0.1);
  border-color: rgba(209, 69, 63, 0.2);
}

.muted {
  font-size: 11px;
  color: var(--ink-400);
}

.row-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 11.5px;
  white-space: nowrap;
}

.row-actions button {
  border: 0;
  background: none;
  padding: 0;
  color: var(--ink-500);
  font-size: 11.5px;
  cursor: pointer;
}

.row-actions button.primary {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--brand-700);
  font-weight: 600;
}

.row-actions button.more {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--ink-500);
}

.row-actions button:hover {
  color: var(--brand-600);
}

.row-actions button.danger {
  color: #d1453f;
}

.pager {
  display: flex;
  justify-content: flex-end;
  padding-top: 14px;
}

/* ---------------- 空态 ---------------- */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48px 20px 40px;
  text-align: center;
}

.empty-icon {
  width: 56px;
  height: 56px;
  border-radius: 18px;
  display: grid;
  place-items: center;
  color: var(--brand-600);
  background: var(--brand-50);
  border: 1px solid var(--brand-100);
  font-size: 24px;
}

.empty-state strong {
  margin-top: 14px;
  font-size: 15px;
  color: var(--ink-800);
}

.empty-state p {
  margin: 6px 0 16px;
  font-size: 12px;
  color: var(--ink-400);
}

/* ---------------- 取件记录 ---------------- */
.pickup-list {
  display: flex;
  flex-direction: column;
}

.pickup-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px 4px;
  border-bottom: 1px solid var(--line);
}

.pickup-item:last-child {
  border-bottom: 0;
}

.pickup-icon {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  color: var(--brand-600);
  background: var(--brand-50);
  flex: 0 0 auto;
}

.pickup-main {
  flex: 1;
  min-width: 0;
}

.pickup-main strong {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12.5px;
  color: var(--ink-800);
}

.pickup-main span {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
}

.pickup-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 0 0 auto;
}

.pickup-actions button {
  border: 0;
  background: none;
  padding: 2px 0;
  font-size: 11.5px;
  color: var(--brand-600);
  cursor: pointer;
}

.pickup-actions button:disabled {
  color: var(--ink-300);
  cursor: not-allowed;
}

.pickup-actions button.danger {
  color: #d1453f;
}

/* ---------------- 设置 ---------------- */
.settings-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  padding-top: 2px;
}

.settings-card {
  padding: 18px;
  border-radius: 16px;
  border: 1px solid rgb(255 255 255 / 0.5);
  background: linear-gradient(160deg, rgb(255 255 255 / 0.6), rgb(255 255 255 / 0.28));
  backdrop-filter: blur(10px) saturate(140%);
  -webkit-backdrop-filter: blur(10px) saturate(140%);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.72),
    0 14px 28px -24px rgb(var(--brand-deep-rgb) / 0.5);
}

html.dark .profile-card {
  border-color: rgb(255 255 255 / 0.13);
  color: #eaf5f3;
  background:
    radial-gradient(120% 150% at 100% 0%, rgb(255 255 255 / 0.1), transparent 58%),
    linear-gradient(
      158deg,
      rgb(255 255 255 / 0.12),
      rgb(255 255 255 / 0.03) 46%,
      rgb(var(--brand-rgb) / 0.18)
    ),
    rgb(10 24 23 / 0.5);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.16),
    0 30px 60px -34px rgb(0 0 0 / 0.7);
}

html.dark .profile-card::after {
  border-color: rgb(255 255 255 / 0.08);
  box-shadow: 0 0 0 66px rgb(255 255 255 / 0.03);
}

html.dark .profile-text h1 {
  color: #fff;
}

html.dark .profile-text p {
  color: rgb(255 255 255 / 0.6);
}

html.dark .profile-meta {
  color: rgb(255 255 255 / 0.62);
}

html.dark .profile-meta .el-icon,
html.dark .meta-dot {
  color: rgb(255 255 255 / 0.4);
  background-color: rgb(255 255 255 / 0.4);
}

html.dark .profile-stats {
  border-top-color: rgb(255 255 255 / 0.1);
}

html.dark .stat-item + .stat-item {
  border-left-color: rgb(255 255 255 / 0.1);
}

html.dark .stat-text span {
  color: rgb(255 255 255 / 0.58);
}

html.dark .stat-text strong {
  color: #fff;
}

html.dark .quota-head {
  color: rgb(255 255 255 / 0.62);
}

html.dark .quota-track {
  background: rgb(255 255 255 / 0.14);
}

html.dark .account-backdrop {
  background-image:
    linear-gradient(180deg, rgb(7 21 20 / 0.5), rgb(7 21 20 / 0.78) 68%, rgb(7 21 20 / 0.94)),
    var(--hero-image);
  filter: blur(30px) saturate(120%);
  opacity: 0.68;
}

html.dark .acc-content {
  border-color: rgb(255 255 255 / 0.13);
  background:
    linear-gradient(
      158deg,
      rgb(255 255 255 / 0.1),
      rgb(255 255 255 / 0.03) 46%,
      rgb(var(--brand-rgb) / 0.16)
    ),
    rgb(10 24 23 / 0.5);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.15),
    inset 0 -1px 0 rgb(var(--brand-rgb) / 0.2),
    0 32px 64px -30px rgb(0 0 0 / 0.72);
}

html.dark .settings-card {
  border-color: rgb(255 255 255 / 0.1);
  background: linear-gradient(160deg, rgb(255 255 255 / 0.08), rgb(255 255 255 / 0.03));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 0.1);
}

.settings-card.wide {
  grid-column: 1 / -1;
}

.card-head {
  margin-bottom: 14px;
}

.card-head h4 {
  font-size: 13.5px;
  color: var(--ink-800);
}

.card-head p {
  margin-top: 4px;
  font-size: 11.5px;
  line-height: 1.6;
  color: var(--ink-400);
}

.avatar-picker {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px;
  margin-bottom: 14px;
  border-radius: 12px;
  background: var(--bg-soft);
}

.avatar-preview {
  position: relative;
  width: 56px;
  height: 56px;
  flex: 0 0 auto;
  padding: 0;
  border: 0;
  border-radius: 18px;
  overflow: hidden;
  display: grid;
  place-items: center;
  font-size: 22px;
  font-weight: 800;
  color: #0b3b37;
  cursor: pointer;
  box-shadow:
    0 10px 22px -14px rgb(0 0 0 / 0.5),
    inset 0 0 0 1px rgb(255 255 255 / 0.28);
}

.avatar-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.avatar-mask {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  font-size: 10.5px;
  font-weight: 600;
  color: #fff;
  background: rgb(9 40 37 / 0.55);
  opacity: 0;
  transition: opacity 0.18s ease;
}

.avatar-preview:hover .avatar-mask,
.avatar-preview:disabled .avatar-mask {
  opacity: 1;
}

.avatar-swatches {
  min-width: 0;
  flex: 1;
}

.avatar-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar-upload-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 12px;
  border-radius: 999px;
  border: 1px solid rgb(var(--brand-rgb) / 0.3);
  background: rgb(var(--glass-tint) / 0.6);
  color: var(--brand-700);
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  transition:
    background 0.18s ease,
    border-color 0.18s ease,
    transform 0.18s ease;
}

.avatar-upload-btn:hover:not(:disabled) {
  background: var(--brand-50);
  border-color: var(--brand-300);
  transform: translateY(-1px);
}

.avatar-upload-btn:disabled {
  cursor: default;
  opacity: 0.7;
}

.avatar-reset-btn {
  border: 0;
  background: transparent;
  color: var(--ink-400);
  font-size: 11.5px;
  cursor: pointer;
  padding: 2px 0;
}

.avatar-reset-btn:hover {
  color: var(--brand-600);
}

.avatar-tip {
  margin-top: 6px;
  font-size: 10.5px;
  line-height: 1.5;
  color: var(--ink-400);
}

.swatch-line {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 8px;
}

.swatch-line > span {
  font-size: 11px;
  color: var(--ink-400);
}

.swatch-row {
  display: flex;
  gap: 9px;
}

.swatch {
  position: relative;
  width: 24px;
  height: 24px;
  padding: 0;
  border-radius: 50%;
  border: 2px solid transparent;
  box-shadow: 0 0 0 1px var(--line);
  cursor: pointer;
  transition:
    transform 0.16s ease,
    box-shadow 0.16s ease;
}

.swatch:hover {
  transform: translateY(-1px);
}

.swatch.active {
  border-color: var(--card);
  box-shadow: 0 0 0 2px var(--brand-500);
}

/* 选中打勾，避免小圆点上仅靠描边难以分辨 */
.swatch.active::after {
  content: '';
  position: absolute;
  left: 50%;
  top: 50%;
  width: 4px;
  height: 8px;
  border: solid #fff;
  border-width: 0 2px 2px 0;
  border-radius: 1px;
  transform: translate(-50%, -62%) rotate(42deg);
  filter: drop-shadow(0 1px 1px rgb(0 0 0 / 0.35));
  pointer-events: none;
}

.email-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  padding: 7px 11px;
  border-radius: 10px;
  border: 1px solid var(--line);
  background: var(--bg-soft);
  font-size: 12.5px;
  color: var(--ink-600);
  word-break: break-all;
}

.strength {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: -6px 0 12px;
}

.strength-track {
  flex: 1;
  height: 5px;
  border-radius: 999px;
  background: var(--bg-soft);
  overflow: hidden;
}

.strength-track i {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: #d1453f;
  transition:
    width 0.24s ease,
    background 0.24s ease;
}

.strength-track i.tone-2 {
  background: #f59e0b;
}

.strength-track i.tone-3 {
  background: var(--brand-500);
}

.strength-track i.tone-4 {
  background: #22c55e;
}

.strength span {
  font-size: 11px;
  color: var(--ink-400);
}

.block {
  width: 100%;
  height: 40px;
  border-radius: 10px;
}

.login-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.login-list li {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 4px;
  border-bottom: 1px solid var(--line);
}

.login-list li:last-child {
  border-bottom: 0;
}

.login-icon {
  width: 30px;
  height: 30px;
  flex: 0 0 auto;
  border-radius: 9px;
  display: grid;
  place-items: center;
  color: var(--brand-600);
  background: var(--brand-50);
}

.login-main {
  flex: 1;
  min-width: 0;
}

.login-main strong {
  display: block;
  font-size: 12.5px;
  color: var(--ink-800);
}

.login-main span {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
}

.login-list em {
  font-style: normal;
  font-size: 10px;
  padding: 2px 7px;
  border-radius: 999px;
  color: var(--brand-700);
  background: var(--brand-50);
  border: 1px solid var(--brand-200);
}

.login-empty {
  padding: 16px 0;
  text-align: center;
  font-size: 12px;
  color: var(--ink-400);
}

.session-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--line);
  font-size: 11.5px;
  color: var(--ink-500);
}

/* ---------------- 弹窗 ---------------- */
.edit-target {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  margin-bottom: 14px;
  border-radius: 12px;
  background: var(--bg-soft);
}

.edit-target strong {
  display: block;
  font-size: 12.5px;
  color: var(--ink-800);
  word-break: break-all;
}

.edit-target span {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
}

.dialog-tip {
  margin-top: 4px;
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--ink-400);
}

.code-row {
  display: flex;
  gap: 8px;
  width: 100%;
}

.detail-loading,
.detail-empty {
  padding: 26px 0;
  text-align: center;
  font-size: 12.5px;
  color: var(--ink-400);
}

.detail-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 340px;
  overflow-y: auto;
}

.detail-item {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.dot-line {
  width: 7px;
  height: 7px;
  margin-top: 5px;
  border-radius: 50%;
  background: var(--brand-400);
  flex: 0 0 auto;
}

.detail-item strong {
  display: block;
  font-size: 12px;
  color: var(--ink-800);
}

.detail-item span {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
}

/* ---------------- 移动端卡片 ---------------- */
.mobile-only {
  display: none;
}

.card-list {
  display: none;
}

.share-card {
  padding: 13px;
  margin-bottom: 10px;
  border-radius: 14px;
  border: 1px solid var(--line);
  background: var(--card);
}

.card-top {
  display: flex;
  align-items: center;
  gap: 10px;
}

.card-title {
  flex: 1;
  min-width: 0;
}

.card-title strong {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12.5px;
  color: var(--ink-800);
}

.card-title span {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  color: var(--ink-400);
}

.card-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 10px;
}

.card-actions {
  display: flex;
  gap: 14px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
}

.card-actions button {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  border: 0;
  background: none;
  padding: 0;
  font-size: 11.5px;
  color: var(--ink-500);
  cursor: pointer;
}

.card-actions button.primary {
  color: var(--brand-700);
  font-weight: 600;
}

.card-actions button.danger {
  color: #d1453f;
}

@media (max-width: 960px) {
  .account-body {
    grid-template-columns: 1fr;
  }
  .acc-nav {
    position: static;
    flex-direction: row;
    overflow-x: auto;
    padding: 8px;
    gap: 6px;
    border-radius: 18px;
    scrollbar-width: none;
  }
  .acc-nav::-webkit-scrollbar {
    display: none;
  }
  .acc-nav::before {
    opacity: 0.5;
  }
  .acc-nav::after {
    display: none;
  }
  .acc-nav-item {
    flex: 0 0 auto;
    height: 34px;
    padding: 0 12px;
    gap: 6px;
    border-radius: 999px;
    border-color: rgb(255 255 255 / 0.55);
    background: rgb(255 255 255 / 0.5);
    font-size: 12px;
    transform: none;
  }
  .acc-nav-item:hover,
  .acc-nav-item.active {
    transform: none;
  }
  .acc-nav-item.active::after {
    display: none;
  }
  .acc-nav-item .el-icon {
    width: auto;
    height: auto;
    background: none;
    box-shadow: none;
  }
  .acc-nav-item.active .el-icon {
    background: none;
    box-shadow: none;
  }
  html.dark .acc-nav-item {
    border-color: rgb(255 255 255 / 0.12);
    background: rgb(255 255 255 / 0.07);
  }
  .acc-nav-item span {
    white-space: nowrap;
  }
  .desktop-only {
    display: none;
  }
  .mobile-only.card-list {
    display: block;
  }
  .settings-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .account-page {
    padding: 20px 0 48px;
  }
  .profile-card {
    padding: 20px 18px 16px;
  }
  .profile-main {
    flex-wrap: wrap;
  }
  .profile-avatar {
    width: 52px;
    height: 52px;
    border-radius: 16px;
    font-size: 22px;
  }
  .profile-text h1 {
    font-size: 20px;
  }
  .profile-meta {
    gap: 6px;
  }
  .meta-dot {
    display: none;
  }
  .profile-actions {
    width: 100%;
    justify-content: flex-end;
  }
  .profile-stats {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px 0;
  }
  .stat-item + .stat-item {
    border-left: 0;
    padding-left: 4px;
  }
  .stat-text strong {
    font-size: 18px;
  }
  .acc-content {
    padding: 14px 12px 16px;
  }
  .section-head {
    flex-direction: column;
    gap: 10px;
  }
  .head-tools {
    width: 100%;
  }
  .search-input {
    flex: 1;
    width: auto;
  }
  .batch-bar {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  .pickup-item {
    flex-wrap: wrap;
  }
  .pickup-actions {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>
